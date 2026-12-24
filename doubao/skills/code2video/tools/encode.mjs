// 编码：逐帧 JPEG（f_00000.jpg …）+ WAV → MP4（H.264 + AAC）。
// 有带 libx264 的 ffmpeg 就用 ffmpeg；没有就在 macOS 上用系统自带的 AVFoundation（encode.swift，第一次用时自动编译并缓存）。
// 用法：node encode.mjs <framesDir> <fps> <audio.wav|-> <out.mp4> [--bitrate 6000000]
import { spawnSync } from 'node:child_process';
import { readdirSync, existsSync, mkdirSync, readFileSync, statSync, rmSync, realpathSync } from 'node:fs';
import { homedir, platform, tmpdir } from 'node:os';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const here = path.dirname(fileURLToPath(import.meta.url));

export function findFfmpeg() {
  for (const c of [process.env.FFMPEG_PATH, 'ffmpeg', '/opt/homebrew/bin/ffmpeg', '/usr/local/bin/ffmpeg'].filter(Boolean)) {
    const r = spawnSync(c, ['-hide_banner', '-encoders'], { encoding: 'utf8', timeout: 10000 });
    if (r.status === 0 && /libx264/.test(r.stdout)) return c;
  }
  return null;
}
// macOS：编译 encode.swift（按源码哈希缓存，源码不变就不重编）
export function swiftEncoder() {
  if (platform() !== 'darwin') return null;
  const src = path.join(here, 'encode.swift');
  const hash = createHash('sha1').update(readFileSync(src)).digest('hex').slice(0, 10);
  // 编译结果按源码哈希缓存：先找已经编好的，再找能写的地方编（豆包工作这类沙箱里 ~/Library/Caches 可能写不进去，就编到临时目录；不写 skill 目录）
  // 10-23 由 math-story-film 改名：旧名字下已经编好的也认，新编的放新名字下
  const dirs = [path.join(homedir(), 'Library/Caches/stem-story-film'), path.join(homedir(), 'Library/Caches/math-story-film'), path.join(homedir(), 'Library/Caches/map-story-film'), path.join(homedir(), 'Library/Caches/vibe-knowledge-film'), path.join(tmpdir(), 'stem-story-film-encoder')];
  for (const d of dirs) { const b = path.join(d, `encode-${hash}`); if (existsSync(b)) return b; }
  for (const d of [dirs[0], dirs[dirs.length - 1]]) {
    try { mkdirSync(d, { recursive: true }); } catch { continue; }
    const bin = path.join(d, `encode-${hash}`);
    const r = spawnSync('swiftc', ['-O', '-suppress-warnings', src, '-o', bin], { stdio: 'inherit' });
    if (r.status === 0 && existsSync(bin)) return bin;
  }
  return null;
}

// AI 标识用的中文字体：环境变量 C2V_LABEL_FONT > macOS 系统字体 > Linux 上 fc-match 找的中文字体
export function labelFont() {
  const cand = [process.env.C2V_LABEL_FONT, '/System/Library/Fonts/Hiragino Sans GB.ttc', '/System/Library/Fonts/STHeiti Medium.ttc', '/System/Library/Fonts/PingFang.ttc', '/Library/Fonts/Arial Unicode.ttf'].filter(Boolean);
  for (const f of cand) if (existsSync(f)) return f;
  const r = spawnSync('fc-match', ['-f', '%{file}', ':lang=zh'], { encoding: 'utf8', timeout: 5000 });
  return r.status === 0 && r.stdout && existsSync(r.stdout.trim()) ? r.stdout.trim() : null;
}
// 片头 4 秒在右上角写 label（默认“本片由 AI 合成”；画面、配音都是 AI 做的，按 AI 生成内容标识的要求放在开头显眼处），最后 0.8 秒淡出
function labelFilter(label, font) {
  const t = String(label).replace(/[:%\\'\n]/g, m => ({ ':': '：', '%': '％', '\\': '', "'": '’', '\n': ' ' })[m]), f = font.replace(/'/g, "'\\''");
  return `drawtext=fontfile='${f}':text='${t}':fontsize=30:fontcolor=white@0.92:box=1:boxcolor=black@0.4:boxborderw=12:x=w-tw-w*0.06:y=h*0.06:alpha='if(lt(t,3.2),1,max(0,(4-t)/0.8))':enable='lt(t,4)'`;
}

export function encode({ framesDir, fps, audio, out, bitrate = 6_000_000, label = null }) {
  const frames = readdirSync(framesDir).filter(f => /^f_\d{5}\.jpg$/.test(f)).sort();
  const n = frames.length;
  if (!n) throw new Error(`没有帧：${framesDir}`);
  if (frames[n - 1] !== `f_${String(n - 1).padStart(5, '0')}.jpg`) throw new Error(`帧不连续（${n} 个文件，最后一个是 ${frames[n - 1]}），先把 frames 渲染完整`);
  const hasAudio = audio && audio !== '-' && existsSync(audio);
  mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
  const ff = findFfmpeg(), font = label && ff ? labelFont() : null;
  let r, labeled = false;
  if (ff) {
    labeled = !!(label && font);
    r = spawnSync(ff, ['-y', '-hide_banner', '-loglevel', 'error', '-framerate', String(fps), '-i', path.join(framesDir, 'f_%05d.jpg'),
      ...(hasAudio ? ['-i', audio] : []),
      '-c:v', 'libx264', '-preset', 'fast', '-b:v', String(bitrate), '-maxrate', String(Math.round(bitrate * 1.5)), '-bufsize', String(bitrate * 2),
      // 帧是 JPEG（BT.601 全范围），要按 709 矩阵转换，和下面的 709 标签一致；只打标签不转换，播放器按 709 解，绿色发暗、红色偏橙（10-31 实测最大偏差 32/255）
      '-vf', [label && font ? labelFilter(label, font) : null, 'scale=in_range=pc:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int'].filter(Boolean).join(','),
      '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-g', String(fps * 2),
      ...(hasAudio ? ['-c:a', 'aac', '-b:a', '192k', '-ar', '48000'] : []), '-movflags', '+faststart', out], { stdio: 'inherit' });
  } else {
    const bin = swiftEncoder();
    if (!bin) throw new Error('没有可用的编码器：装一个带 libx264 的 ffmpeg（或设置 FFMPEG_PATH），macOS 上也可以装 Xcode 命令行工具（xcode-select --install）');
    r = spawnSync(bin, [framesDir, String(n), String(fps), hasAudio ? audio : '-', out, String(bitrate)], { stdio: 'inherit' });
  }
  if (r.status !== 0) throw new Error('编码失败');
  // 沙箱里（豆包工作、Claude Code）AVFoundation 存文件会在旁边留下一个同样大的 <成片>.sb-xxxx 中间文件，删掉
  const od = path.dirname(path.resolve(out)), ob = path.basename(out) + '.sb-';
  for (const f of readdirSync(od)) if (f.startsWith(ob)) try { rmSync(path.join(od, f)); } catch {}
  return { out, frames: n, seconds: n / fps, mb: +(statSync(out).size / 1e6).toFixed(1), encoder: ff ? 'ffmpeg' : 'AVFoundation', label: label ? (labeled ? 'ok' : (ff ? '没找到中文字体' : '没有 ffmpeg')) : 'off' };
}

const realOf = p => { try { return realpathSync(path.resolve(p)); } catch { return path.resolve(p); } };
if (process.argv[1] && realOf(process.argv[1]) === realOf(fileURLToPath(import.meta.url))) {   // 两边都取真实路径比：云电脑上技能目录是软链接
  const argv = process.argv.slice(2);
  const i = argv.indexOf('--bitrate');
  const bitrate = i >= 0 ? Number(argv.splice(i, 2)[1]) : undefined;
  const j = argv.indexOf('--label'), label = j >= 0 ? argv.splice(j, 2)[1] : null;
  const [framesDir, fps, audio, out] = argv;
  if (!out) { console.error('用法：node encode.mjs <framesDir> <fps> <audio.wav|-> <out.mp4> [--bitrate 6000000] [--label 本片由 AI 合成]'); process.exit(2); }
  const res = encode({ framesDir, fps: Number(fps), audio, out, bitrate, label });
  console.log(res);
  if (label && res.label !== 'ok') console.log(`注意：片头的 AI 标识没加上（${res.label}）。按 AI 生成内容标识的要求，交付说明里写明“本片由 AI 合成”，或者装好中文字体（或设 C2V_LABEL_FONT）再出片`);
}
