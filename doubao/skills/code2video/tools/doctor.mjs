// 环境自检：node doctor.mjs
// 查 Node 版本、无头浏览器、字体（含公式字体）、编码器、图片文字识别（OCR）、生图密钥、能不能连上维基共享资源。缺什么就说怎么补，不自动安装任何东西。
import { launch, chromePath } from './cdp.mjs';
import { findFfmpeg } from './encode.mjs';
import { spawnSync } from 'node:child_process';
import { platform, availableParallelism, totalmem } from 'node:os';
import { safeFetch } from './safe.mjs';

const ok = (m) => console.log(`✓ ${m}`), bad = (m) => console.log(`✗ ${m}`), note = (m) => console.log(`· ${m}`);
let fatal = 0;

const [major] = process.versions.node.split('.').map(Number);
if (major >= 22) ok(`Node ${process.versions.node}`);
else { bad(`Node ${process.versions.node}：需要 22 以上（用到了全局 WebSocket）`); fatal++; }
note(`CPU ${availableParallelism()} 核，内存 ${(totalmem() / 2 ** 30).toFixed(0)} GB；渲染默认 ${Math.max(2, Math.min(8, availableParallelism() - 1))} 个进程`);

let exe = null;
try { exe = chromePath(); ok(`浏览器：${exe}`); } catch (e) { bad(e.message); fatal++; }
if (exe) {
  const t0 = Date.now();
  const b = await launch();
  try {
    const page = await b.open('about:blank');
    const MATH = ['STIXGeneral', 'STIX Two Text', 'Latin Modern Roman', 'Latin Modern Math', 'Times New Roman', 'Liberation Serif', 'DejaVu Serif'];   // 和 engine/tex.js 的 TEX_FONT 同一个顺序
    const fonts = await page.run(`(() => {
      const c = document.createElement('canvas').getContext('2d');
      const w = f => { c.font = '40px ' + f; return c.measureText('永和九年岁在癸丑 Moon 0123 xyz∏∑√').width; };
      const list = ['Songti SC', 'PingFang SC', 'Hiragino Sans GB', 'Avenir Next', 'Didot', 'Baskerville', 'Noto Serif CJK SC', 'Noto Sans CJK SC', 'Microsoft YaHei', 'SimSun', ...${JSON.stringify(MATH)}];
      return list.map(f => [f, w('"' + f + '", monospace') !== w('monospace') || w('"' + f + '", serif') !== w('serif')]);
    })()`);
    const has = new Map(fonts), mathFont = MATH.find(f => has.get(f));
    const have = fonts.filter(([f, v]) => v && !MATH.includes(f)).map(([f]) => f), miss = fonts.filter(([f, v]) => !v && !MATH.includes(f)).map(([f]) => f);
    if (mathFont === 'STIXGeneral' || mathFont === 'STIX Two Text') ok(`公式字体：${mathFont}`);
    else note(`公式字体：没有 STIXGeneral（macOS 自带），公式用 ${mathFont || '系统默认的衬线字体'} 排；连乘号、积分号这类符号可能不好看。出片前用 node <skill>/tools/texsheet.mjs 把要用的公式画一张图看看`);
    if (has.get('Songti SC') && has.get('PingFang SC')) ok(`字体：${have.join('、')}`);
    else note(`字体：有 ${have.join('、') || '无'}；没有 ${miss.join('、')}。引擎会按字体列表依次兜底，画面会和 macOS 上不一样`);
  } finally { await b.close(); }
  const sec = (Date.now() - t0) / 1000;
  if (sec > 5) note(`浏览器启动用了 ${sec.toFixed(0)} 秒（第一次启动或在沙箱里会慢，之后会快）`);
  // 3D 镜头（three 幕）要 WebGL：无头浏览器关了显卡，用软件模拟显卡 SwiftShader
  const g = await launch({ webgl: true });
  try {
    const page = await g.open('about:blank');
    const r = await page.run(`(() => {
      const gl = document.createElement('canvas').getContext('webgl2') || document.createElement('canvas').getContext('webgl');
      if (!gl) return null;
      const d = gl.getExtension('WEBGL_debug_renderer_info');
      return { renderer: d ? gl.getParameter(d.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER), max: gl.getParameter(gl.MAX_TEXTURE_SIZE) };
    })()`);
    if (r) ok(`3D（three.js）：能用，${/SwiftShader/i.test(r.renderer) ? '软件模拟显卡 SwiftShader' : r.renderer}；3D 每秒画面出片比 2D 慢好几倍，只给关键步骤用`);
    else note('3D（three.js）：这台机器上建不起 WebGL，three 幕会报错；改用 2D 版式（geo、plot 等），并告诉用户');
  } catch (e) { note(`3D（three.js）：检查时出错（${String(e.message).slice(0, 80)}），three 幕可能用不了`); }
  finally { await g.close(); }
}

const ff = findFfmpeg();
const swift = platform() === 'darwin' && spawnSync('swiftc', ['--version'], { timeout: 20000 }).status === 0;   // 只查一次：沙箱里 xcrun 第一次可能要十几秒
if (ff) ok(`编码：ffmpeg（${ff}，带 libx264）`);
else if (swift) ok('编码：macOS AVFoundation（第一次出片时自动编译 encode.swift）');
else { bad('编码：没有带 libx264 的 ffmpeg，也不是带 Xcode 命令行工具的 macOS。装 ffmpeg 或设置 FFMPEG_PATH'); fatal++; }

if (swift) ok('图片文字识别：macOS Vision（presets/stem/tools/image/ocr.mjs，检查 AI 图里有没有字）');
else note('图片文字识别：只在 macOS 上可用；别的系统要人工检查 AI 图里有没有字');

if (process.env.ARK_API_KEY) ok(`生图：已设置 ARK_API_KEY${process.env.ARK_IMAGE_MODEL ? `，模型 ${process.env.ARK_IMAGE_MODEL}` : '，但还没设 ARK_IMAGE_MODEL（火山方舟控制台里的模型 ID 或推理接入点 ID）'}`);
else note('生图：没设 ARK_API_KEY。先搜公有领域真图；要用 AI 图时，优先用当前 Agent 自带的生图工具（如豆包工作的 Seedream 生图 skill），或让用户自己设密钥、在即梦里手动生成（见 presets/stem/references/images.md、references/assets.md）');

// 联网：配图下载（维基共享资源）走 safe.mjs；连不上早点说，别等做到一半
if (process.env.MSF_NO_NET === '1') note('联网：设了 MSF_NO_NET=1，不查');
else {
  const UA = { 'User-Agent': 'code2video/0.1 (education video research)' };
  const probes = [['维基共享资源', 'https://commons.wikimedia.org/w/api.php?action=query&meta=siteinfo&format=json', 'commons.wikimedia.org']];
  const once = (url, host) => safeFetch(url, { allow: [host], headers: UA, timeout: 5000, maxBytes: 2 * 2 ** 20 });
  const res = await Promise.all(probes.map(([name, url, host]) => once(url, host).catch(() => once(url, host))   // 偶尔第一次连接会卡，再试一次
    .then(r => [name, r.ok ? null : `HTTP ${r.status}`], e => [name, e.message])));
  const fail = res.filter(([, e]) => e);
  if (!fail.length) ok(`联网：${res.map(([n]) => n).join('、')}连得上（搜公有领域配图用）`);
  else note(`联网：${fail.map(([n, e]) => `${n}连不上（${e}）`).join('；')}。搜不了公有领域配图：数理片一般不用图，要图时先告诉用户`);
}

// 配音来源（engine/audio.mjs）：没有配音也能出片，旁白靠字幕
{
  const { ttsEngine } = await import('../engine/audio.mjs');
  const e = ttsEngine();
  if (e === 'say') ok('配音：macOS say（本机打样用）');
  else if (e === 'cmd') ok('配音：外接命令 ' + process.env.C2V_TTS_CMD);
  else note('配音：这台机器没有合成语音（不是 macOS，也没设 C2V_TTS_CMD）。片子照样要配音：在豆包工作里用平台的配音工具（seed-audio），build 之后照它打印的步骤配，见 SKILL.md“配音”');
}
console.log(fatal ? `\n有 ${fatal} 项必须先解决` : '\n可以出片');
process.exit(fatal ? 1 : 0);
