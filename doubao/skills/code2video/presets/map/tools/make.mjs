// 一条片子的全部命令都从这里走。每个会出画面的步骤之前都先自动编译剧本（story.json → story.data.js、film.html），不用单独跑 check。
// 用法：node make.mjs <片子目录> [步骤…] [--from 秒 --to 秒] [--workers N] [--yes] [--force] [--keep-frames] [--bitrate 6000000]
// 步骤（大约耗时，2.5 分钟的片子、8 核 Mac）：
//   check            检查并编译剧本，打印分镜时间表（不到 1 秒）
//   places           按 places.list.txt 批量查坐标，写 places.json 和路线预览图（每个地名 1–3 秒，要联网）
//   map              按地名表准备地图数据 mapdata.js：地形、海岸线、河流（第一次要下载地形，先列清单，加 --yes 才下；
//                    用户一开始同意过“N MB 以内直接下”就加 --yes-under N；不下载就加 --cached 只用缓存；
//                    --z 级别、--bbox 范围、--margin 外扩比例、--no-detail 会原样交给 map-data.mjs）。
//                    剧本 check 过以后再跑一次，会给推近的镜头补清楚的地形
//   qa               质检（约 10 秒；带 --from/--to 只查一段，几秒）
//   fix              自动修质检里的“重点地名被挡”“人物标记被挡”：挪小注、换标签方位、换人物停靠位置，每试一次都重新质检那一段，
//                    留下能过的（一般 1–3 分钟，最多 3 分钟；后台跑，用等待工具等它结束）
//   contact          拼板，每页 16 格，标时刻和字幕（几秒）
//   stills 12 30.5   关键帧 PNG（每张不到 1 秒）
//   preview          样片：--from 到 --to（默认 0–25 秒），带配乐（约 30 秒）
//   music            配乐（自动按剧本编曲；片子目录里有 music.mjs 就用它）（几秒）
//   poster           只出一张图（剧本写 "format": "poster" 的形势图、路线图）：check → 质检这一刻 → out/<图名>.png（十几秒）
//   all              默认：check → qa → music → 逐帧 → 编码 → 拼板（约 3–5 分钟），出完写 out/交付说明.md
//                    质检有问题就停、不出片；用户明确同意照样出时加 --force：文件名和画面右上角都标“未准出草稿”
// 退出码：0 完成；1 有步骤没通过（质检没过时不出片）；2 输入有问题或被规则拦下（用法、地名没坐标、地图范围露出南海）；
//        3 要先征得用户同意（下载地形瓦片）；4 出了“未准出草稿”（--force），不能当终稿交付
import { spawnSync } from 'node:child_process';
import { existsSync, readFileSync, writeFileSync, rmSync, mkdirSync, readdirSync, statSync, copyFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { encode } from './encode.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const flag = name => { const i = argv.indexOf(name); if (i < 0) return undefined; const v = argv[i + 1]; argv.splice(i, 2); return v; };
const bool = name => { const i = argv.indexOf(name); if (i < 0) return false; argv.splice(i, 1); return true; };
const workers = flag('--workers'), fromArg = flag('--from'), toArg = flag('--to'), bitrate = flag('--bitrate');
const keepFrames = bool('--keep-frames'), force = bool('--force'), yes = bool('--yes'), cachedOnly = bool('--cached'), noDetail = bool('--no-detail'), flicker = bool('--flicker');
const zArg = flag('--z'), bboxArg = flag('--bbox'), marginArg = flag('--margin'), yesUnder = flag('--yes-under');
const [dirArg, ...stepArgs] = argv;
if (!dirArg) { console.error('用法：node make.mjs <片子目录> [check|places|map|qa|contact|stills t…|preview|music|all] …'); process.exit(2); }
const dir = path.resolve(dirArg);
if (!existsSync(path.join(dir, 'story.json'))) { console.error(`${dir} 里没有 story.json（先用 new.mjs 新建片子）`); process.exit(2); }
const film = path.join(dir, 'film.html'), out = path.join(dir, 'out');
mkdirSync(out, { recursive: true });
const framesDir = path.join(dir, '.frames'), wav = path.join(out, 'music.wav'), qaPass = path.join(out, '.qa-pass');   // .qa-pass：全片质检通过时剧本、引擎、图片的指纹
const node = (script, args, opts = {}) => spawnSync(process.execPath, [script, ...args], { stdio: 'inherit', ...opts }).status ?? 1;
const render = args => node(path.join(here, 'render.mjs'), [...args, ...(workers ? ['--workers', workers] : [])]);
const TLof = () => JSON.parse(readFileSync(film, 'utf8').match(/<script id="timeline" type="application\/json">([\s\S]*?)<\/script>/)[1]);
let compiled = null, draft = false, qaState = 'not-run', mapStatus = 0, checkOnly = false;   // checkOnly：这次只跑 check，还没生成的插图先只提醒
// 编译剧本；draft 为真时编成“未准出草稿”版（画面右上角一直有标记）
const check = (o = {}) => {
  const want = o.draft ? 'draft' : 'final';
  if (compiled === want) return true;
  const ok = node(path.join(here, 'story.mjs'), [dir, ...(o.draft ? ['--draft'] : []), ...(checkOnly ? ['--pending-ok'] : [])]) === 0;
  compiled = ok ? want : null;
  return ok;
};
// 逐帧图能不能接着用：剧本、引擎、地图数据、图片一变就作废（免得续跑时混进旧画面）
function inputsStamp() {
  const h = createHash('sha1');
  for (const f of ['film.html', 'story.data.js', 'mapdata.js', 'custom.js', ...['core.js', 'map.js', 'image.js', 'player.js'].map(x => `engine/${x}`)]) {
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
  check,
  places() { return node(path.join(here, 'places.mjs'), [dir]) === 0; },
  map() {
    const pass = [...(yes ? ['--yes'] : []), ...(yesUnder ? ['--yes-under', yesUnder] : []), ...(cachedOnly ? ['--cached'] : []), ...(noDetail ? ['--no-detail'] : []), ...(zArg ? ['--z', zArg] : []), ...(bboxArg ? ['--bbox', bboxArg] : []), ...(marginArg ? ['--margin', marginArg] : [])];
    mapStatus = node(path.join(here, 'map-data.mjs'), [dir, ...pass]);
    return mapStatus === 0;
  },
  qa() {
    if (!check()) return false;
    const part = fromArg !== undefined || toArg !== undefined;
    const report = path.join(out, part ? `qa_${fromArg ?? 0}-${toArg ?? 'end'}.md` : 'qa.md');
    // 出全片前的质检另查“一闪”：渲染之前就发现，免得出完片再返工
    const ok = node(path.join(here, 'qa.mjs'), [film, report, ...(part ? ['--from', String(fromArg ?? 0), '--to', String(toArg ?? TLof().duration)] : []), ...(workers ? ['--workers', workers] : []),
      ...(fullRun || flicker ? ['--flicker'] : [])]) === 0;
    if (!part) { qaState = ok ? 'pass' : 'fail'; if (ok) writeFileSync(qaPass, inputsStamp()); else rmSync(qaPass, { force: true }); }
    return ok;
  },
  music() {
    if (!check()) return false;
    const own = path.join(dir, 'music.mjs');
    return (existsSync(own) ? node(own, [film, wav], { cwd: dir }) : node(path.join(here, 'music.mjs'), [film, wav])) === 0;
  },
  stills(times) {
    if (!times.length) { console.error('stills 后面要跟时刻，例如：stills 3 18.5 60'); return false; }
    return check() && render(['stills', film, path.join(out, 'stills'), ...times]) === 0;
  },
  contact() { return check({ draft }) && render(['contact', film, path.join(out, 'contact.jpg')]) === 0; },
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
  fix() { // 先拿到最新的全片质检结果（剧本、地名、地图、素材在那之后都没改过就不重跑），再交给 fix.mjs 试；剧本改了，后面的步骤要重新编译
    console.log('fix：逐个试，每试一次都重新质检那一段，一般 1–3 分钟（最多 3 分钟）。在后台跑的，用等待工具等它结束，别中途改成手动');
    const qj = path.join(out, 'qa.json'), newer = f => existsSync(path.join(dir, f)) && statSync(path.join(dir, f)).mtimeMs > statSync(qj).mtimeMs;
    if (!existsSync(qj) || ['story.json', 'places.json', 'mapdata.js', 'assets.json', 'custom.js'].some(newer)) steps.qa();
    else console.log('（剧本没改过，用上次的全片质检结果）');
    const ok = node(path.join(here, 'fix.mjs'), [dir]) === 0;
    compiled = null;
    return ok;
  },
  poster() { // 形势图：质检只看出图的那一刻；质检不过不出图，--force 出“未准出草稿”
    if (!check()) return false;
    let TL = TLof();
    if (!TL.poster) { console.error('剧本不是形势图：story.json 写 "format": "poster"，只写一幕地图（见 references/story-format.md 第 9 节）'); return false; }
    const ok = node(path.join(here, 'qa.mjs'), [film, path.join(out, 'qa.md')]) === 0;
    qaState = ok ? 'pass' : 'fail';
    if (!ok && !force) { console.error('形势图质检有问题（见 out/qa.md），没有出图：先改到 0 个问题（用户明确同意照样出草稿时才加 --force）'); return false; }
    if (!ok) { draft = true; console.log('质检有问题，--force：照样出图，但这是“未准出草稿”，图上和文件名都会标出来'); if (!check({ draft: true })) return false; TL = TLof(); }
    const sd = path.join(dir, '.poster');
    rmSync(sd, { recursive: true, force: true });
    if (render(['stills', film, sd, String(TL.poster.t)]) !== 0) return false;
    const title = (TL.title || path.basename(dir)).replace(/[\\/:*?"<>|]/g, '_'), dst = path.join(out, `${title}${draft ? '（未准出草稿）' : ''}.png`);
    copyFileSync(path.join(sd, readdirSync(sd).find(f => f.endsWith('.png'))), dst);
    rmSync(sd, { recursive: true, force: true });
    if (!draft) rmSync(path.join(out, `${title}（未准出草稿）.png`), { force: true });
    console.log(`${draft ? '未准出草稿' : '形势图'}：${dst}（1920×1080 PNG）`);
    deliveryNote(TL, { out: dst, poster: true, mb: +(statSync(dst).size / 1e6).toFixed(1) });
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

// 交付说明：能自动查到的都填上，替用户做的决定留给模型补。终稿、草稿都写，模型照着它给用户写交付的话
function deliveryNote(TL, res) {
  const J = f => { try { return JSON.parse(readFileSync(path.join(dir, f), 'utf8')); } catch { return null; } };
  const mmss = x => `${Math.floor(x / 60)}:${String(Math.round(x % 60)).padStart(2, '0')}`;
  const story = (() => { try { return JSON.parse(readFileSync(path.join(dir, 'story.data.js'), 'utf8').replace(/^[\s\S]*?window\.STORY\s*=\s*/, '').replace(/;\s*$/, '')); } catch { return {}; } })();
  const imgs = Object.values(story.images || {}), real = imgs.filter(x => !x.ai), ai = imgs.filter(x => x.ai);
  const places = (J('places.json')?.places || []).filter(p => !p.auto);
  const unsure = places.filter(p => !p.checked && !['high'].includes(p.conf));
  const facts = existsSync(path.join(dir, 'facts.md')) ? readFileSync(path.join(dir, 'facts.md'), 'utf8').split('\n').filter(l => /^\|/.test(l) && !/^\|\s*-/.test(l) && !/片中说法|（例）/.test(l)) : [];
  const disputed = facts.filter(l => { const c = l.split('|').map(x => x.trim()); return /异说|一说|争议|两说|存疑/.test(c[c.length - 2] || ''); });
  const flick = existsSync(path.join(out, 'flicker.md')) ? readFileSync(path.join(out, 'flicker.md'), 'utf8').split('\n')[0].replace(/（.*/, '') : '';
  let credits = [];
  try { credits = JSON.parse(readFileSync(path.join(dir, 'mapdata.js'), 'utf8').replace(/^[\s\S]*?window\.MAPDATA\s*=\s*/, '').replace(/;\s*$/, '')).credits || []; } catch {}
  const lines = [
    `# 交付说明：${TL.title || path.basename(dir)}${draft ? '（未准出草稿）' : ''}`, '',
    ...(draft ? [`> **这是未准出草稿**：质检没有通过（问题见 out/qa.md），是用户同意后用 --force 出的，画面右上角标着“未准出草稿”。不能当终稿发布；改到质检 0 个问题后重新出${res.poster ? '图' : '片'}。`, ''] : []),
    ...(res.poster ? [`- 形势图：${path.relative(dir, res.out)}（1920×1080 PNG，${res.mb} MB，可以直接放进课件）`] : [`- 成片：${path.relative(dir, res.out)}（${mmss(res.seconds)}，${res.mb} MB，1920×1080，${TL.fps} 帧/秒）`]),
    `- 质检：${qaState === 'pass' ? '0 个问题' : qaState === 'fail' ? '有问题没改完（见 out/qa.md）' : '这次没有跑全片质检'}${flick && !res.poster ? `；${flick}` : ''}`,
    ...(res.poster ? [] : [`- 声音：${existsSync(wav) ? `配乐由程序按剧本合成${existsSync(path.join(dir, 'music.mjs')) ? '（片子自带 music.mjs）' : ''}，响度约 -14 LUFS，没有人试听过` : '没有配乐'}；没有配音（旁白）`]),
    `- 图片：${real.length ? `真图 ${real.length} 张（${real.map(x => x.cap || x.file).slice(0, 4).join('；')}）` : '没有用真图'}；${ai.length ? `AI 图 ${ai.length} 张（片头标“AI 生成”${ai.some(x => x.imagined) ? `；画了真实人物的 ${ai.filter(x => x.imagined).length} 张图上标“AI 想象”` : ''}${real.length && ai.some(x => !x.imagined) ? '；其余图上标“AI 示意”' : ''}）` : '没有 AI 图'}`,
    ...(real.length ? ['- 真图为什么合适（请用户核对：画的是不是这个人这件事、是史书不是小说）：', ...real.map(x => `  - ${x.cap || x.file}：${x.fit || '没写理由（要补上，或换图）'}`)] : []),
    `- 地名：${places.length} 个；${unsure.length ? `没人工核对过、只有一个来源或拿不准的 ${unsure.length} 个：${unsure.map(p => p.name).join('、')}` : '都核对过或多源一致'}`,
    `- 史料：facts.md 登记 ${facts.length} 条${disputed.length ? `，其中 ${disputed.length} 条有异说或口径说明（片中按 facts.md 的口径讲）` : ''}`,
    `- ${res.poster ? '图下方' : '片尾'}：参考书目、图片出处和“示意”说明；地图数据来源不上画面${credits.length ? `：${credits.map(x => ({ 'Terrain Tiles': 'AWS Terrain Tiles', OpenStreetMap: '© OpenStreetMap 贡献者' })[x] || x).join('、')}` : ''}（公开发布时写进简介）`,
    '- 发布时：简介里写清出处和“地图为示意”；用了 AI 图的，平台上按要求声明“含 AI 生成内容”', '',
    '## 要你补上的（交付时一起告诉用户）', '',
    '- 替用户定了什么：切口、类型、风格、配图、时长里，没问用户、自己定的逐条写上', '- 有哪些假设、哪些地方要用户再看一眼（史料、地名、图片）', '',
  ];
  writeFileSync(path.join(out, '交付说明.md'), lines.join('\n'));
  console.log(`\n${lines.join('\n')}\n（已写入 ${path.join(out, '交付说明.md')}）`);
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
checkOnly = plan.every(([s]) => s === 'check');
if (fullRun && (fromArg !== undefined || toArg !== undefined) && plan.some(([s]) => s === 'qa')) { console.error('出全片时质检要查全片，别带 --from/--to'); process.exit(2); }
const t0 = Date.now();
let qaFailed = false;
for (const [s, arg] of plan) {
  console.log(`\n── ${s} ──`);
  const ok = steps[s](arg || []);
  if (!ok) {
    if (s === 'qa' && fullRun && force) { draft = true; console.log('质检有问题，--force：照样出片，但这是“未准出草稿”——文件名和画面上都会标出来，不能当终稿交付'); continue; }
    if (s === 'qa' && !fullRun) { qaFailed = true; console.log('质检有问题（见上面的报告路径）；后面不出片的步骤照常做'); continue; }
    console.error(s === 'qa' ? '质检有问题，没有出片：先改到 0 个问题（用户明确同意照样出草稿时才加 --force）' : `${s} 没通过`);
    process.exit(s === 'map' ? mapStatus || 1 : 1);
  }
}
console.log(`\n${draft ? '出了未准出草稿（质检没过），不能当终稿交付' : qaFailed ? '做完了，但质检有问题' : '完成'}，用时 ${((Date.now() - t0) / 1000).toFixed(0)} 秒`);
process.exit(draft ? 4 : qaFailed ? 1 : 0);
