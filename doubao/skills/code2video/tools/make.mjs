// 自由画面片子的总入口（片子目录 F 里有 build.mjs、scene.js；build.mjs 用 engine/film.mjs 写 film.html）：
//   node make.mjs F build                        跑 F/build.mjs：配音、配乐、混音、写 film.html
//   node make.mjs F stills 3.5 12 40.2           出这几个时刻的 PNG → F/out/stills/
//   node make.mjs F sheet [--every 2] [--from 0 --to 60]   拼板（每格标时刻和字幕）→ F/out/sheet.jpg（多页 _2、_3…），用 Read 一页页看
//   node make.mjs F check                        自查：页面报错、画面停住的段落、音轨长度、单帧耗时和全片预计时间 → F/out/check.md
//   node make.mjs F film [--workers N] [--from a --to b]  渲染 + 编码 → F/out/<片名>.mp4（可续跑；--from/--to 只出一段当样片）
// 超过前台时限的平台上 film 会被转到后台，用一次“等待输出”拿结果，不要轮询。
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync, statSync, readdirSync, rmSync } from 'node:fs';
import { availableParallelism } from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { launch, uses3d } from './cdp.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const flag = (name, dflt) => { const i = argv.indexOf(name); if (i < 0) return dflt; const v = argv[i + 1]; argv.splice(i, 2); return v; };
const every = Number(flag('--every', 0)), from = flag('--from'), to = flag('--to'), workersArg = flag('--workers');
const [dirArg, cmd = 'check', ...rest] = argv;
if (!dirArg) { console.error('用法：node make.mjs <片子目录> build|stills|sheet|check|film'); process.exit(2); }
const F = path.resolve(dirArg), film = path.join(F, 'film.html'), OUT = path.join(F, 'out');
mkdirSync(OUT, { recursive: true });
const run = (args, opts = {}) => { const r = spawnSync(process.execPath, args, { stdio: 'inherit', ...opts }); if (r.status !== 0) process.exit(r.status || 1); };
const tl = () => JSON.parse(readFileSync(film, 'utf8').match(/<script id="timeline" type="application\/json">([\s\S]*?)<\/script>/)[1]);
const needFilm = () => { if (!existsSync(film)) { console.error('还没有 film.html：先跑 make.mjs F build'); process.exit(2); } };
const workers = () => Number(workersArg || Math.max(2, Math.min(8, availableParallelism() - 1)));

// 统一剧本：片子目录里有 film.json 就交给 film.mjs（字卡、自由画面、地图、推导四种镜头一条时间轴）
if (existsSync(path.join(F, 'film.json'))) {
  const { run: runFilm } = await import('./film.mjs');
  await runFilm(F, cmd, rest, { every, workers: workersArg });
  process.exit(process.exitCode ?? 0);
}

if (cmd === 'build') {
  run([path.join(F, 'build.mjs')], { cwd: F });
} else if (cmd === 'stills') {
  needFilm(); run([path.join(here, 'render.mjs'), 'stills', film, path.join(OUT, 'stills'), ...rest]);
} else if (cmd === 'sheet') {
  needFilm(); const T = tl(), a = Number(from ?? 0), b = Number(to ?? T.duration), step = every || Math.max(1, Math.round((b - a) / 48));
  const times = []; for (let t = a + step / 2; t < b; t += step) times.push(+t.toFixed(2));
  run([path.join(here, 'render.mjs'), 'contact', film, path.join(OUT, 'sheet.jpg'), ...times.map(String)]);
} else if (cmd === 'check') {
  needFilm(); const T = tl(), lines = [], warn = [];
  const browser = await launch({ webgl: uses3d(film) });
  try {
    const page = await browser.open(pathToFileURL(film).href);
    const ok = await page.run('typeof window.__frame === "function"');
    if (!ok) throw new Error('页面没初始化：' + page.errors.join('\n'));
    await page.run('window.__ready');
    const t0 = Date.now(); const probe = [0.1, 0.5, 0.9].map(x => +(x * T.duration).toFixed(2));
    for (const t of probe) await page.run(`(__frame(${t}, 'image/jpeg', 0.9), 1)`);
    const per = (Date.now() - t0) / probe.length / 1000, frames = Math.round(T.duration * (T.fps || 30)), w = workers();
    const est = frames * per / w * 1.15 + frames * 0.02;
    lines.push(`- 片长 ${T.duration.toFixed(1)} 秒，${frames} 帧；单帧约 ${per.toFixed(2)} 秒；${w} 个进程预计全片渲染加编码约 ${(est / 60).toFixed(1)} 分钟。`);
    const mot = await page.run(`__motion(0.5)`);
    let run0 = null; const still = [];
    for (const [t, d] of mot) { if (d < 0.6) { if (run0 == null) run0 = t - 0.5; } else { if (run0 != null && t - 0.5 - run0 >= 4) still.push([run0, t - 0.5]); run0 = null; } }
    if (run0 != null && T.duration - run0 >= 4) still.push([run0, T.duration]);
    if (still.length) warn.push(`画面停住（4 秒以上几乎不动）：${still.map(([a, b]) => `${a.toFixed(1)}–${b.toFixed(1)} 秒`).join('、')}。讲到要紧处画面要跟着动（推近、标注、换角度），真要停就说明为什么。`);
    if (page.errors.length) warn.push('页面报错：' + page.errors.slice(0, 5).join(' | '));
  } finally { await browser.close(); }
  const wav = path.join(OUT, 'audio.wav');
  if (!existsSync(wav)) warn.push('没有 out/audio.wav：build 没跑或没混音。');
  else { const b = readFileSync(wav), sr = b.readUInt32LE(24), n = (statSync(wav).size - 44) / 4; const d = n / sr; if (Math.abs(d - T.duration) > 0.3) warn.push(`音轨 ${d.toFixed(1)} 秒，和片长 ${T.duration.toFixed(1)} 秒对不上。`); }
  const md = `# 自查\n\n${lines.join('\n')}\n\n${warn.length ? warn.map(x => '- ⚠ ' + x).join('\n') : '- 没发现问题。'}\n\n还要人眼看：拼板（make.mjs F sheet）一页页看完，按 references/qa.md 的清单过一遍。\n`;
  writeFileSync(path.join(OUT, 'check.md'), md); console.log(md);
} else if (cmd === 'film') {
  needFilm(); const T = tl(), name = (T.title || path.basename(F)).replace(/[\\/:*?"<>|]/g, '_');
  const frames = path.join(OUT, from || to ? 'frames_part' : 'frames');
  if (from || to) rmSync(frames, { recursive: true, force: true });
  const t0 = Date.now();
  run([path.join(here, 'render.mjs'), 'frames', film, frames, '--workers', String(workers()), ...(from ? ['--from', from] : []), ...(to ? ['--to', to] : [])]);
  const t1 = Date.now(), mp4 = path.join(OUT, `${name}${from || to ? '_样片' : ''}.mp4`);
  const wav = path.join(OUT, 'audio.wav');
  run([path.join(here, 'encode.mjs'), frames, String(T.fps || 30), existsSync(wav) && !(from || to) ? wav : '-', mp4]);
  const mb = (statSync(mp4).size / 1e6).toFixed(1);
  console.log(`成片：${mp4}（${mb} MB）；渲染 ${((t1 - t0) / 1000).toFixed(0)} 秒，编码 ${((Date.now() - t1) / 1000).toFixed(0)} 秒`);
} else { console.error('命令：build | stills | sheet | check | film'); process.exit(2); }
