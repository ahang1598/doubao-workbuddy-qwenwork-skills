// 一条片子的全部命令都从这里走。每个会出画面的步骤之前都先自动编译剧本（story.json → story.data.js、film.html），不用单独跑 check。
// 用法：node make.mjs <片子目录> [步骤…] [--from 秒 --to 秒] [--workers N] [--force] [--keep-frames] [--bitrate 6000000] [--every 2]
// 步骤（大约耗时，2.5 分钟的片子、8 核 Mac；云电脑约慢一倍）：
//   check            检查并编译剧本，打印变量的值和分镜时间表（不到 1 秒）
//   qa               质检（约 10 秒；带 --from/--to 只查一段，几秒）
//   contact          拼板，每页 16 格，标时刻和字幕（几秒）；--every 2 每 2 秒一帧，看动画中段
//   stills 12 30.5   关键帧 PNG（每张不到 1 秒）
//   preview          样片：--from 到 --to（默认 0–25 秒），带配乐（约 30 秒）
//   music            配乐（自动按剧本编曲；片子目录里有 music.mjs 就用它）（几秒）
//   all              默认：check → qa → music → 逐帧 → 编码 → 拼板（约 2–4 分钟），出完写 out/交付说明.md。
//                    质检有问题就停、不出片；剧本、引擎、图片在上次全片质检通过后都没改过，就不再重跑质检。
//                    用户明确同意照样出时加 --force：文件名和画面右上角都标“未准出草稿”
// 退出码：0 完成；1 有步骤没通过（质检没过时不出片）；2 输入有问题（用法不对、剧本有错）；4 出了“未准出草稿”（--force），不能当终稿交付
import { spawnSync } from 'node:child_process';
import { existsSync, readFileSync, writeFileSync, rmSync, mkdirSync, readdirSync, statSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { encode } from './encode.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const flag = name => { const i = argv.indexOf(name); if (i < 0) return undefined; const v = argv[i + 1]; argv.splice(i, 2); return v; };
const bool = name => { const i = argv.indexOf(name); if (i < 0) return false; argv.splice(i, 1); return true; };
const workers = flag('--workers'), fromArg = flag('--from'), toArg = flag('--to'), bitrate = flag('--bitrate'), every = flag('--every');
const keepFrames = bool('--keep-frames'), force = bool('--force');
const [dirArg, ...stepArgs] = argv;
if (!dirArg) { console.error('用法：node make.mjs <片子目录> [check|qa|contact|stills t…|preview|music|all] …'); process.exit(2); }
const dir = path.resolve(dirArg);
if (!existsSync(path.join(dir, 'story.json'))) { console.error(`${dir} 里没有 story.json（先用 new.mjs 新建片子）`); process.exit(2); }
const film = path.join(dir, 'film.html'), out = path.join(dir, 'out');
mkdirSync(out, { recursive: true });
const framesDir = path.join(dir, '.frames'), wav = path.join(out, 'music.wav'), qaPass = path.join(out, '.qa-pass');   // .qa-pass：全片质检通过时剧本、引擎、图片的指纹
const node = (script, args, opts = {}) => spawnSync(process.execPath, [script, ...args], { stdio: 'inherit', ...opts }).status ?? 1;
const render = args => node(path.join(here, 'render.mjs'), [...args, ...(workers ? ['--workers', workers] : [])]);
const TLof = () => JSON.parse(readFileSync(film, 'utf8').match(/<script id="timeline" type="application\/json">([\s\S]*?)<\/script>/)[1]);
const explicitCheck = stepArgs.includes('check');
let compiled = null, draft = false, qaState = 'not-run', storyBad = false;
// 编译剧本；draft 为真时编成“未准出草稿”版（画面右上角一直有标记）。出画面的步骤前自动编译时只报问题，不打印分镜表
const check = (o = {}) => {
  const want = o.draft ? 'draft' : 'final';
  if (compiled === want) return true;
  const ok = node(path.join(here, 'story.mjs'), [dir, ...(o.draft ? ['--draft'] : []), ...(explicitCheck && !o.draft ? [] : ['--quiet'])]) === 0;
  compiled = ok ? want : null;
  if (!ok) storyBad = true;
  return ok;
};
// 剧本、引擎、自定义画面、图片的指纹：逐帧图能不能接着用、全片质检的结果还算不算数，都看它
function inputsStamp() {
  const h = createHash('sha1');
  for (const f of ['film.html', 'story.data.js', 'custom.js', ...['core.js', 'tex.js', 'image.js', 'viz.js', 'geo.js', 'player.js', 'three3d.js'].map(x => `engine/${x}`)]) {
    const p = path.join(dir, f);
    h.update(f + ':' + (existsSync(p) ? createHash('sha1').update(readFileSync(p)).digest('hex') : '-') + '\n');
  }
  const img = path.join(dir, 'assets/img');
  if (existsSync(img)) for (const f of readdirSync(img).sort()) { const st = statSync(path.join(img, f)); h.update(`${f}:${st.size}:${st.mtimeMs}\n`); }
  return h.digest('hex');
}

function sliceWav(src, dst, from, to) { // 截一段 PCM WAV（样片用）
  const buf = readFileSync(src);
  let off = 12, fmt = null, data = null;
  while (off + 8 <= buf.length) {
    const id = buf.toString('ascii', off, off + 4), len = buf.readUInt32LE(off + 4);
    if (id === 'fmt ') fmt = { off: off + 8, len };
    if (id === 'data') { data = { off: off + 8, len }; break; }
    off += 8 + len + (len % 2);
  }
  const sr = buf.readUInt32LE(fmt.off + 4), align = buf.readUInt16LE(fmt.off + 12);
  const a = Math.min(data.len, Math.round(from * sr) * align), b = Math.min(data.len, Math.round(to * sr) * align);
  const body = buf.subarray(data.off + a, data.off + b), head = Buffer.from(buf.subarray(0, data.off));
  head.writeUInt32LE(head.length - 8 + body.length, 4);
  head.writeUInt32LE(body.length, data.off - 4);
  writeFileSync(dst, Buffer.concat([head, body]));
}

const steps = {
  check: () => check(),
  qa() {
    if (!check()) return false;
    const part = fromArg !== undefined || toArg !== undefined;
    // 出全片时：上次全片质检通过以后，剧本、引擎、图片都没改过，就不再重跑（省一遍质检的时间）
    if (fullRun && !part && existsSync(qaPass) && readFileSync(qaPass, 'utf8') === inputsStamp()) {
      console.log('剧本、引擎、图片在上次全片质检通过以后都没改过，沿用那次的结果（0 个问题，见 out/qa.md）');
      qaState = 'pass';
      return true;
    }
    const report = path.join(out, part ? `qa_${fromArg ?? 0}-${toArg ?? 'end'}.md` : 'qa.md');
    const ok = node(path.join(here, 'qa.mjs'), [film, report, ...(part ? ['--from', String(fromArg ?? 0), '--to', String(toArg ?? TLof().duration)] : []), ...(workers ? ['--workers', workers] : [])]) === 0;
    if (!part) { qaState = ok ? 'pass' : 'fail'; if (ok) writeFileSync(qaPass, inputsStamp()); else rmSync(qaPass, { force: true }); }
    return ok;
  },
  music() {
    if (!check({ draft })) return false;
    const own = path.join(dir, 'music.mjs');
    return (existsSync(own) ? node(own, [film, wav], { cwd: dir }) : node(path.join(here, 'music.mjs'), [film, wav])) === 0;
  },
  stills(times) {
    if (!times.length) { console.error('stills 后面要跟时刻，例如：stills 3 18.5 60'); return false; }
    return check() && render(['stills', film, path.join(out, 'stills'), ...times]) === 0;
  },
  contact() { // 默认每句字幕中间一帧；--every 2 改成每 2 秒一帧（看动画中段），配 --from/--to 只看一段
    if (!check({ draft })) return false;
    if (!every) return render(['contact', film, path.join(out, 'contact.jpg')]) === 0;
    const TL = TLof(), from = Number(fromArg ?? 0), to = Math.min(Number(toArg ?? TL.duration), TL.duration), ts = [];
    for (let x = from + 0.5; x < to; x += Number(every)) ts.push(x.toFixed(2));
    return render(['contact', film, path.join(out, `contact_every${every}s.jpg`), ...ts]) === 0;
  },
  preview() {
    if (!check()) return false;
    const TL = TLof(), from = Number(fromArg ?? 0), to = Math.min(Number(toArg ?? Math.min(25, TL.duration)), TL.duration);
    const pdir = path.join(dir, `.preview_${from}-${to}`);
    if (render(['frames', film, pdir, '--from', String(from), '--to', String(to)]) !== 0) return false;
    if (!existsSync(wav)) steps.music();
    let audio = '-';
    if (existsSync(wav)) { audio = path.join(pdir, 'audio.wav'); sliceWav(wav, audio, from, to); }
    const res = encode({ framesDir: pdir, fps: TL.fps, audio, out: path.join(out, `preview_${from}-${to}s.mp4`), bitrate: Number(bitrate || 6e6) });
    console.log(`样片：${res.out}（${res.seconds.toFixed(1)} 秒，${res.mb} MB，${res.encoder}）`);
    rmSync(pdir, { recursive: true, force: true });
    return true;
  },
  frames() {
    if (!check({ draft })) return false;
    const stamp = inputsStamp(), sf = path.join(framesDir, '.stamp');
    if (existsSync(framesDir) && (!existsSync(sf) || readFileSync(sf, 'utf8') !== stamp)) { console.log('剧本、图片或引擎改过了，旧的逐帧图作废、重新渲染'); rmSync(framesDir, { recursive: true, force: true }); }
    mkdirSync(framesDir, { recursive: true });
    writeFileSync(sf, stamp);
    return render(['frames', film, framesDir]) === 0;
  },
  encode() {
    const TL = TLof(), n = Math.round(TL.duration * TL.fps);
    if (!existsSync(path.join(framesDir, `f_${String(n - 1).padStart(5, '0')}.jpg`))) { console.error(`帧还没渲染完（需要 ${n} 帧），先跑 frames`); return false; }
    if (!!TL.draft !== draft) { console.error(draft ? '逐帧图不是草稿版：先跑 frames' : '逐帧图是“未准出草稿”版：质检改到 0 个问题后重新跑全片'); return false; }
    // 终稿只能从质检通过的那一版剧本出：逐帧图的指纹要和全片质检通过时的一样（防止改了剧本没质检、或者跳过质检直接 frames encode）
    const passed = existsSync(qaPass) && existsSync(path.join(framesDir, '.stamp')) && readFileSync(qaPass, 'utf8') === readFileSync(path.join(framesDir, '.stamp'), 'utf8');
    if (!draft && !passed) { console.error('这一版剧本还没有通过全片质检，不出终稿：跑 node make.mjs <目录>（会先质检）；用户明确同意出草稿时加 --force'); return false; }
    if (!draft) qaState = 'pass';
    if (!existsSync(wav)) console.log('没有 out/music.wav，成片没有声音');
    const title = (TL.title || path.basename(dir)).replace(/[\\/:*?"<>|]/g, '_');
    const res = encode({ framesDir, fps: TL.fps, audio: existsSync(wav) ? wav : '-', out: path.join(out, `${title}${draft ? '（未准出草稿）' : ''}.mp4`), bitrate: Number(bitrate || 6e6) });
    console.log(`${draft ? '未准出草稿' : '成片'}：${res.out}（${res.seconds.toFixed(1)} 秒，${res.mb} MB，${res.encoder}）`);
    if (!draft) rmSync(path.join(out, `${title}（未准出草稿）.mp4`), { force: true });   // 出了终稿，旧的草稿删掉，免得发错
    if (!keepFrames) rmSync(framesDir, { recursive: true, force: true });
    deliveryNote(TL, res);
    return true;
  },
};

// 交付说明：能自动查到的都填上（片长、质检、算出来的数、前提、模拟、出处、配乐、图片），替用户做的决定和要老师复核的留给模型补。
// 终稿、草稿都写；模型照着它给用户写交付的话
function deliveryNote(TL, res) {
  const mmss = x => `${Math.floor(x / 60)}:${String(Math.round(x % 60)).padStart(2, '0')}`;
  const story = (() => { try { return JSON.parse(readFileSync(path.join(dir, 'story.data.js'), 'utf8').replace(/^[\s\S]*?window\.STORY\s*=\s*/, '').replace(/;\s*$/, '')); } catch { return {}; } })();
  const imgs = Object.values(story.images || {}), real = imgs.filter(x => !x.ai), ai = imgs.filter(x => x.ai);
  const facts = existsSync(path.join(dir, 'facts.md')) ? readFileSync(path.join(dir, 'facts.md'), 'utf8').split('\n').filter(l => /^\|/.test(l) && !/^\|\s*-/.test(l) && !/片中说法|变量\s*\||（例）/.test(l)) : [];
  const computed = (story.facts || []).filter(f => f.calc !== undefined).length;
  // 说法核对：facts.md 里登记的定性结论（比较、倍数、因果、术语、仪器、近似值），逐条列给老师复核
  const claims = (() => {
    const md = existsSync(path.join(dir, 'facts.md')) ? readFileSync(path.join(dir, 'facts.md'), 'utf8') : '';
    const sec = (md.match(/^##\s*说法核对[^\n]*\n([\s\S]*?)(?=^##\s|(?![\s\S]))/m) || [])[1] || '';
    return sec.split('\n').filter(l => ((/^\|/.test(l) && !/^\|\s*-/.test(l)) || /^\s*[-*]\s+\S/.test(l)) && !/片中说法/.test(l) && !/（例）/.test(l))
      .map(l => (/^\|/.test(l) ? l.split('|').map(x => x.trim()).filter(Boolean) : [l.replace(/^\s*[-*]\s+/, '').trim()])).filter(c => c.length).map(c => c[1] ? `${c[0]}（依据：${c[1]}）` : c[0]);
  })();
  const scenes = story.scenes || [];
  const formulas = scenes.filter(s => s.formula).map(s => `第 ${s.i + 1} 幕 ${s.formula.steps.length} 步`);
  const geos = scenes.filter(s => s.geo).map(s => `第 ${s.i + 1} 幕`);
  const threes = scenes.filter(s => s.three).map(s => `第 ${s.i + 1} 幕 ${Math.round(s.t1 - s.t0)} 秒`);
  const sims = scenes.filter(s => s.sim).map(s => `第 ${s.i + 1} 幕 ${s.sim.results.length} ${s.sim.unit}，固定种子 ${s.sim.seed}，结果 ${s.sim.kind === 'pi' ? s.sim.rate.toFixed(3) : `${(s.sim.rate * 100).toFixed(1)}%`}`);
  const sources = story.sources || [];
  const assume = story.assume || [];
  const lines = [
    `# 交付说明：${TL.title || path.basename(dir)}${draft ? '（未准出草稿）' : ''}`, '',
    ...(draft ? ['> **这是未准出草稿**：质检没有通过（问题见 out/qa.md），是用户同意后用 --force 出的，画面右上角标着“未准出草稿”。不能当终稿发布；改到质检 0 个问题后重新出片。', ''] : []),
    `- 成片：${path.relative(dir, res.out)}（${mmss(res.seconds)}，${res.mb} MB，1920×1080，${TL.fps} 帧/秒）。交付时把这个文件发给用户，不要只写路径`,
    `- 质检：${qaState === 'pass' ? '0 个问题' : qaState === 'fail' ? '有问题没改完（见 out/qa.md）' : '这次没有跑全片质检'}；算出来的数 ${computed} 个，都由剧本里的算式算出、逐条核对过（明细在 out/qa.md 末尾）`,
    `- 前提假设：${assume.length ? `${assume.join('；')}（推导时画面上有）` : '剧本没写 assume'}`,
    ...(story.textbook ? [`- 教材口径：${story.textbook}`] : []),
    ...(formulas.length ? [`- 公式推导：${formulas.join('，')}`] : []),
    ...(geos.length ? [`- 几何作图：${geos.join('，')}（示意图，比例按剧本里的坐标画）`] : []),
    ...(threes.length ? [`- 3D 镜头：${threes.join('，')}（示意图，不按真实比例；交付时告诉用户哪些是 3D 示意）`] : []),
    ...(sims.length ? [`- 模拟：${sims.join('；')}；种子是事先定的，没有挑结果`] : []),
    `- 查证类：facts.md 登记 ${facts.length} 行（前提、常数、纪录、引文的口径和出处）${sources.length ? `；图表旁标了数据来源：${sources.join('；')}` : ''}`,
    ...(claims.length ? ['- 片中的定性说法（facts.md“说法核对”，交付时请老师逐条复核）：', ...claims.map((c, i) => `  ${i + 1}. ${c}`)]
      : ['- 片中的定性说法：facts.md 的“说法核对”没有登记（比较、倍数和基准、因果、术语、仪器用法、近似值），交付前补上，再请老师复核']),
    `- 片尾：参考 ${(story.refs || []).length} 条${(story.refs || []).length ? `（${(story.refs || []).slice(0, 3).join('；')}${(story.refs || []).length > 3 ? ' 等' : ''}）` : ''}`,
    `- 声音：${existsSync(wav) ? `配乐由程序按剧本合成${existsSync(path.join(dir, 'music.mjs')) ? '（片子自带 music.mjs）' : ''}，响度约 -14 LUFS，没有人试听过` : '没有配乐'}；没有配音（旁白）`,
    `- 图片：${real.length ? `真图 ${real.length} 张（${real.map(x => x.cap || x.file).slice(0, 4).join('；')}）` : '没有用真图'}；${ai.length ? `AI 图 ${ai.length} 张（片头标“AI 生成”${real.length ? '，图上标“AI 示意”' : ''}）` : '没有 AI 图'}`,
    `- 画幅：只有横屏 16:9，没有竖屏版和配音，别向用户许诺`,
    ...(ai.length ? ['- 发布时：平台上按要求声明“含 AI 生成内容”'] : []), '',
    '## 要你补上的（交付时一起告诉用户）', '',
    '- 替用户定了什么：切口、学段和教材、前提口径（取值、近似）、风格、时长里，没问用户、自己定的逐条写上',
    '- 请老师复核的：上面列的定性说法逐条写上；推导有没有跳步、术语和记号是不是和教材一致、查证类事实的出处、留题答案',
    '- 有哪些地方是示意或简化（几何图的比例、模型和现实的差别）', '',
  ];
  writeFileSync(path.join(out, '交付说明.md'), lines.join('\n'));
  console.log(`\n${lines.join('\n')}\n（已写入 ${path.join(out, '交付说明.md')}）`);
  console.log(`\n下一步（交付，必做）：把 ${path.relative(dir, res.out)} 作为文件发给用户；在回复里用几句话写清片长、讲了什么、替用户定了什么、前提假设、请老师复核哪几处（照上面的交付说明整理）。只发文件、不写说明不算交付；出完片不用再抽帧复核。`);
}

const plan = [];
for (let i = 0; i < stepArgs.length; i++) {
  const s = stepArgs[i];
  if (s === 'stills') { const ts = []; while (i + 1 < stepArgs.length && !isNaN(Number(stepArgs[i + 1]))) ts.push(stepArgs[++i]); plan.push(['stills', ts]); }
  else if (s === 'all') plan.push(['check'], ['qa'], ['music'], ['frames'], ['encode'], ['contact']);
  else if (steps[s]) plan.push([s]);
  else { console.error(`不认识的步骤：${s}`); process.exit(2); }
}
if (!plan.length) plan.push(['check'], ['qa'], ['music'], ['frames'], ['encode'], ['contact']);
const fullRun = plan.some(([s]) => s === 'frames' || s === 'encode');
if (fullRun && (fromArg !== undefined || toArg !== undefined) && plan.some(([s]) => s === 'qa')) { console.error('出全片时质检要查全片，别带 --from/--to'); process.exit(2); }
const t0 = Date.now();
let qaFailed = false;
for (const [s, arg] of plan) {
  console.log(`\n── ${s} ──`);
  const ok = steps[s](arg || []);
  if (!ok) {
    if (s === 'qa' && fullRun && force) { draft = true; console.log('质检有问题，--force：照样出片，但这是“未准出草稿”——文件名和画面上都会标出来，不能当终稿交付'); continue; }
    if (s === 'qa' && !fullRun) { qaFailed = true; console.log('质检有问题（见上面的报告路径）；后面不出片的步骤照常做'); continue; }
    if (storyBad) { console.error('剧本有问题（见上面列的几条），先改 story.json 再跑'); process.exit(2); }
    console.error(s === 'qa' ? '质检有问题，没有出片：先改到 0 个问题（用户明确同意照样出草稿时才加 --force）' : `${s} 没通过`);
    process.exit(1);
  }
}
console.log(`\n${draft ? '出了未准出草稿（质检没过），不能当终稿交付' : qaFailed ? '做完了，但质检有问题' : '完成'}，用时 ${((Date.now() - t0) / 1000).toFixed(0)} 秒`);
process.exit(draft ? 4 : qaFailed ? 1 : 0);
