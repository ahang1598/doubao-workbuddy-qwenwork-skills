// 统一剧本（film.json）：校验、骨架、四种镜头拼在一条时间轴（字卡、自由画面、推导、地图）、出片、配音切分。离线，约两分钟。
// node --test tests/*.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, existsSync, readFileSync, writeFileSync, rmSync, mkdirSync, readdirSync } from 'node:fs';
import { tmpdir, platform } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const C = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const env = { ...process.env, C2V_TTS: 'none' };
const node = (...args) => spawnSync(process.execPath, args, { encoding: 'utf8', env, timeout: 300000 });
const make = (F, ...a) => node(path.join(C, 'tools/make.mjs'), F, ...a);
const tmp = () => mkdtempSync(path.join(tmpdir(), 'c2v-u-'));

test('校验：超过 18 字的句子、不认识的镜头、没登记的角色都报出来', () => {
  const F = tmp();
  try {
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', scenes: [
      { shot: 'card', type: 'title', title: 't', lines: ['这一句话写得实在是太长了超过了十八个字的上限啦'] },
      { shot: 'video', lines: ['一句'] },
      { shot: 'free', id: 'a', lines: [{ who: '小熊', zh: '你好' }] }] }));
    const r = make(F, 'build');
    assert.equal(r.status, 2);
    assert.match(r.stderr, /超过 18 字/); assert.match(r.stderr, /shot 要写/); assert.match(r.stderr, /没在 cast 里登记/);
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('骨架：new.mjs 默认出 film.json，build 通过，check 报占位文字', () => {
  const root = tmp(), F = path.join(root, 'f');
  try {
    let r = node(path.join(C, 'tools/new.mjs'), F, '--title', '测试', '--form', 'explain'); assert.equal(r.status, 0, r.stderr);
    for (const f of ['film.json', 'scene.js', 'facts.md']) assert.ok(existsSync(path.join(F, f)), f);
    r = make(F, 'build'); assert.equal(r.status, 0, r.stderr);
    r = make(F, 'check'); assert.equal(r.status, 1);
    assert.match(readFileSync(path.join(F, 'out/check.md'), 'utf8'), /占位文字/);
  } finally { rmSync(root, { recursive: true, force: true }); }
});

test('字卡 + 自由画面 + 推导：一条时间轴、静帧、出片（渲染卡住自动重开续上）', () => {
  const F = tmp();
  try {
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({
      title: '测试', theme: 'paper', derive: { textbook: '测试', assume: ['测试前提'] },
      scenes: [
        { shot: 'card', type: 'title', title: '测试', dur: 2 },
        { shot: 'free', id: 'dot', lines: ['一个点在走'] },
        { shot: 'derive', id: 'f', type: 'formula', lines: ['长方形面积是长乘宽', '长乘宽等于面积'], steps: [{ tex: 'S=a\\times b', line: 1 }] },
        { shot: 'card', type: 'summary', items: ['一', '二'], lines: ['小结一下'] }] }));
    writeFileSync(path.join(F, 'scene.js'), "FILM.scene('dot', u => { FILM.ctx.fillStyle = '#c33'; FILM.ctx.beginPath(); FILM.ctx.arc(300 + u * 200, 500, 40, 0, 7); FILM.ctx.fill(); });\n");
    writeFileSync(path.join(F, 'facts.md'), '# 事实账本\n\n## 说法核对\n\n- 长方形面积 = 长 × 宽\n');
    let r = make(F, 'build'); assert.equal(r.status, 0, r.stdout + r.stderr);
    assert.match(r.stdout, /还差配音：\d+ 句没有声音/); assert.ok(existsSync(path.join(F, 'voice/todo.json')));   // 测试环境没有合成语音
    const TL = JSON.parse(readFileSync(path.join(F, 'out/timeline.json'), 'utf8'));
    assert.deepEqual(TL.segs.map(s => s.engine), ['free', 'free', 'derive', 'free']);
    assert.ok(TL.duration > 8 && existsSync(path.join(F, 'out/mix.wav')));
    const mid = TL.segs[2], t = (mid.uf0 + (mid.f1 - mid.f0) / 2) / 30;
    r = make(F, 'stills', String(t.toFixed(2))); assert.equal(r.status, 0, r.stderr);
    // 没配音：check 报出来，film 不出无声版；用户要纯字幕版时写 voice: false 才出
    make(F, 'check'); assert.match(readFileSync(path.join(F, 'out/check.md'), 'utf8'), /还有 \d+ 句没有配音/);
    r = make(F, 'film', '--workers', '2'); assert.equal(r.status, 2); assert.match(r.stderr, /不出无声版/);
    const fj = JSON.parse(readFileSync(path.join(F, 'film.json'), 'utf8')); fj.voice = false; writeFileSync(path.join(F, 'film.json'), JSON.stringify(fj));
    r = make(F, 'build'); assert.equal(r.status, 0, r.stderr); assert.doesNotMatch(r.stdout, /还差配音/);
    // 渲染看门狗：每个引擎第一次画到第 10 帧时假装卡死（C2V_TEST_HANG），3 秒超时后自动重开续上，片子照样出
    r = spawnSync(process.execPath, [path.join(C, 'tools/make.mjs'), F, 'film', '--workers', '2'], { encoding: 'utf8', timeout: 300000, env: { ...env, C2V_FRAME_TIMEOUT: '3', C2V_TEST_HANG: '10' } });
    assert.equal(r.status, 0, r.stdout + r.stderr); assert.match(r.stdout, /自动重开续上/);
    const mp4 = path.join(F, 'out/测试.mp4'); assert.ok(existsSync(mp4));
    const p = spawnSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', mp4], { encoding: 'utf8' });
    if (p.status === 0) assert.ok(Math.abs(Number(p.stdout) - TL.duration) < 0.2, `成片 ${p.stdout} 秒，时间轴 ${TL.duration} 秒`);
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('地图镜头：玄奘示例 build，不相邻的地图幕之间自动插空白幕，静帧能出', () => {
  const root = tmp(), F = path.join(root, 'x');
  try {
    let r = node(path.join(C, 'tools/new.mjs'), F, '--example', 'unified-xuanzang'); assert.equal(r.status, 0, r.stderr);
    r = make(F, 'build'); assert.equal(r.status, 0, r.stdout + r.stderr);
    const story = JSON.parse(readFileSync(path.join(F, '.shots/map/story.json'), 'utf8'));
    assert.ok(story.embedded && story.scenes.some(s => s.custom === '__gap'), '要插空白幕');
    const TL = JSON.parse(readFileSync(path.join(F, 'out/timeline.json'), 'utf8'));
    const m = TL.segs.find(s => s.engine === 'map');
    r = make(F, 'stills', String(((m.uf0 + 30) / 30).toFixed(2))); assert.equal(r.status, 0, r.stderr);
  } finally { rmSync(root, { recursive: true, force: true }); }
});

test('配音切分：一幕一段的录音按停顿切回一句一个文件', { skip: platform() !== 'darwin' }, () => {
  const F = tmp();
  try {
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', scenes: [{ shot: 'card', type: 'points', id: 'p', items: ['一', '二', '三'], lines: ['第一句话', '第二句话', '第三句话'] }] }));
    mkdirSync(path.join(F, 'voice/scenes'), { recursive: true });
    const s = spawnSync('say', ['-v', 'Tingting', '--file-format=WAVE', '--data-format=LEI16@24000', '-o', path.join(F, 'voice/scenes/p.wav'), '第一句话[[slnc 900]]第二句话[[slnc 900]]第三句话']);
    if (s.status !== 0) return;
    const r = make(F, 'voices', 'split'); assert.equal(r.status, 0, r.stderr);
    const man = JSON.parse(readFileSync(path.join(F, 'voice/manifest.json'), 'utf8'));
    assert.equal(man.length, 3); for (const e of man) assert.ok(existsSync(path.join(F, 'voice', e.file)));
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('配音切分：句内停顿比句间还长（古诗文常见）时，也切在句与句之间', { skip: platform() !== 'darwin' }, async () => {
  const { readWav, writeWav } = await import(path.join(C, 'engine/audio.mjs'));
  const F = tmp();
  try {
    const lines = ['若夫淫雨霏霏，连月不开，', '阴风怒号，浊浪排空，', '登斯楼也，', '则有去国怀乡，忧谗畏讥，', '满目萧然，感极而悲者矣。'];
    const say = lines.map((l, i) => i === 0 ? '若夫淫雨霏霏，[[slnc 800]]连月不开，' : i === 3 ? '则有去国怀乡，[[slnc 700]]忧谗畏讥，' : l);   // 句内插 0.8、0.7 秒停顿，句间只有 0.35 秒
    const parts = [];
    for (const [i, t] of say.entries()) { const f = path.join(F, `l${i}.wav`); if (spawnSync('say', ['-v', 'Tingting', '--file-format=WAVE', '--data-format=LEI16@24000', '-o', f, t]).status !== 0) return; parts.push(readWav(f).chs[0]); }
    const sr = 24000, gap = Math.round(sr * 0.35), x = new Float32Array(parts.reduce((a, p) => a + p.length, 0) + gap * (parts.length - 1)), cuts = [];
    let o = 0; parts.forEach((p, i) => { x.set(p, o); o += p.length; if (i < parts.length - 1) { cuts.push((o + gap / 2) / sr); o += gap; } });
    mkdirSync(path.join(F, 'voice/scenes'), { recursive: true }); writeWav(path.join(F, 'voice/scenes/p.wav'), sr, x);
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', scenes: [{ shot: 'card', type: 'points', id: 'p', items: ['一'], lines }] }));
    const r = make(F, 'voices', 'split'); assert.equal(r.status, 0, r.stderr); assert.match(r.stdout, /切好了：p/);
    const man = JSON.parse(readFileSync(path.join(F, 'voice/manifest.json'), 'utf8'));
    assert.deepEqual(man.map(e => e.text), lines);
    let t = 0; man.slice(0, -1).forEach((e, i) => { t += readWav(path.join(F, 'voice', e.file)).chs[0].length / sr; assert.ok(Math.abs(t - cuts[i]) < 0.15, `第 ${i + 1} 刀切在 ${t.toFixed(2)} 秒，句间在 ${cuts[i].toFixed(2)} 秒`); });
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('配音清单：一项是一个人连着说的几句；切好的按原文认，拆幕改名不用重配，改了字只补那一句（11-03 豆包工作拆幕后手动改名重切）', async () => {
  const { writeWav } = await import(path.join(C, 'engine/audio.mjs'));
  const F = tmp(), sr = 16000;
  // 合成“录音”：每句一段 220 Hz 的声音（每字 0.2 秒），句间 0.7 秒静音
  const rec = (file, texts) => { const segs = texts.map(t => Math.round(sr * 0.2 * [...t].length)), gap = Math.round(sr * 0.7), x = new Float32Array(segs.reduce((a, b) => a + b, 0) + gap * (segs.length + 1)); let o = gap; for (const n of segs) { for (let i = 0; i < n; i++) x[o + i] = 0.3 * Math.sin(2 * Math.PI * 220 * i / sr); o += n + gap; } writeWav(file, sr, x); };
  const film = scenes => writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', cast: { 小免: { desc: '清脆童声' } }, scenes }));
  const todo = () => JSON.parse(readFileSync(path.join(F, 'voice/todo.json'), 'utf8'));
  try {
    film([{ shot: 'card', type: 'points', id: 'a', items: ['一'], lines: ['第一句话', { who: '小免', zh: '总指挥靠谁呀' }, '第三句'] },
          { shot: 'card', type: 'points', id: 'b', items: ['二'], lines: ['第四句话来了'] }]);
    let r = make(F, 'voices'); assert.equal(r.status, 0, r.stderr);
    let T = todo();
    assert.deepEqual(T.map(t => [t.save, t.who, t.lines.length]), [['voice/scenes/a-1.mp3', '', 2], ['voice/scenes/a-2.mp3', '小免', 1], ['voice/scenes/b.mp3', '', 1]]);
    assert.equal(T[1].voice, '清脆童声');
    mkdirSync(path.join(F, 'voice/scenes'), { recursive: true });
    for (const t of T) rec(path.join(F, t.save.replace(/\.mp3$/, '.wav')), t.lines.map(l => l.text));
    r = make(F, 'voices', 'split'); assert.equal(r.status, 0, r.stderr); assert.match(r.stdout, /切好了：a-1、a-2、b/);
    const man = JSON.parse(readFileSync(path.join(F, 'voice/manifest.json'), 'utf8'));
    assert.equal(man.length, 4); for (const e of man) assert.ok(existsSync(path.join(F, 'voice', e.file)), e.file);
    assert.equal(readdirSync(path.join(F, 'voice/scenes/used')).length, 3);
    // 拆幕、改幕名、调顺序：句子原文没变，清单为空
    film([{ shot: 'card', type: 'points', id: 'x', items: ['一'], lines: ['第一句话'] },
          { shot: 'card', type: 'points', id: 'y', items: ['二'], lines: [{ who: '小免', zh: '总指挥靠谁呀' }, '第四句话来了'] },
          { shot: 'card', type: 'points', id: 'z', items: ['三'], lines: ['第三句'] }]);
    make(F, 'voices'); assert.deepEqual(todo(), []);
    // 改了一句的字：只列这一句；再跑 split 不会拿挪走的旧录音切
    film([{ shot: 'card', type: 'points', id: 'x', items: ['一'], lines: ['第一句话改了'] },
          { shot: 'card', type: 'points', id: 'y', items: ['二'], lines: [{ who: '小免', zh: '总指挥靠谁呀' }, '第四句话来了'] }]);
    make(F, 'voices'); T = todo();
    assert.deepEqual(T.map(t => [t.save, t.text]), [['voice/scenes/x.mp3', '第一句话改了']]);
    r = make(F, 'voices', 'split'); assert.match(r.stdout, /没找到要切的录音/);
    // 录音和清单的字数差太多（配错了段）：报出来，不登记
    rec(path.join(F, 'voice/scenes/x.wav'), ['第一句话改了第一句话改了第一句话改了第一句话改了第一句话改了第一句话改了']);
    r = make(F, 'voices', 'split'); assert.match(r.stdout, /x：没切开（录音长短和字数差太多/);
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('第二批：六张新卡下一览示例都能编译、出静帧；配色套能选、写错报出来；新积木自动带上', () => {
  const F = tmp();
  try {
    const base = JSON.parse(readFileSync(path.join(C, 'examples/looks-gallery2/film.json'), 'utf8'));
    writeFileSync(path.join(F, 'scene.js'), readFileSync(path.join(C, 'examples/looks-gallery2/scene.js'), 'utf8'));
    for (const look of ['datamap', 'software', 'news', 'score', 'wordcard', 'datafy']) {
      writeFileSync(path.join(F, 'film.json'), JSON.stringify({ ...base, look }));
      let r = make(F, 'build'); assert.equal(r.status, 0, look + ' build\n' + r.stdout + r.stderr);
      assert.match(r.stdout, new RegExp(`风格卡 ${look}（`));
      const html = readFileSync(path.join(F, '.shots/free/film.html'), 'utf8');
      for (const k of ['astro.js', 'timeline.js', 'flow.js', 'ui.js', 'chart.js', 'music.js']) assert.ok(html.includes('kits/' + k), look + ' 缺 ' + k);
      r = make(F, 'stills', '29.5', '61.5'); assert.equal(r.status, 0, look + ' stills\n' + r.stdout + r.stderr);
    }
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ ...base, look: 'papercut:mint' }));
    let r = make(F, 'build'); assert.equal(r.status, 0, r.stderr); assert.match(r.stdout, /papercut（剪纸绘本（童趣），mint 配色；可换 default \/ peach）/);
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ ...base, look: { preset: 'glowline', variant: 'nope' } }));
    r = make(F, 'build'); assert.equal(r.status, 2); assert.match(r.stderr, /look glowline 没有「nope」这套配色：可选 default \/ ocean \/ forest/);
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('第三批：四张新卡下一览示例能编译、出静帧；竖屏出 1080×1920、不许地图幕；音效名写错报出来；歌谣骨架能编译', () => {
  const F = tmp();
  try {
    const base = JSON.parse(readFileSync(path.join(C, 'examples/looks-gallery3/film.json'), 'utf8'));
    writeFileSync(path.join(F, 'scene.js'), readFileSync(path.join(C, 'examples/looks-gallery3/scene.js'), 'utf8'));
    for (const look of ['lyric', 'scrapbook', 'pixel', 'toy3d']) {
      writeFileSync(path.join(F, 'film.json'), JSON.stringify({ ...base, look }));
      let r = make(F, 'build'); assert.equal(r.status, 0, look + ' build\n' + r.stdout + r.stderr);
      const html = readFileSync(path.join(F, '.shots/free/film.html'), 'utf8');
      for (const k of ['aids.js', 'sports.js', 'pixel.js']) assert.ok(html.includes('kits/' + k), look + ' 缺 ' + k);
      if (look === 'pixel') assert.ok(html.includes('kits/brush.js') && html.includes('"style":"pixel"'), '像素卡要带像素滤镜');
      r = make(F, 'stills', '14', '26'); assert.equal(r.status, 0, look + ' stills\n' + r.stdout + r.stderr);
    }
    // 竖屏
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ ...base, look: 'scrapbook', aspect: '9:16', scenes: base.scenes.slice(0, 4).map((sc, i) => i === 2 ? { ...sc, lines: ['直尺量一量，这条线五点五厘米。'], dur: undefined } : sc) }));
    let r = make(F, 'build'); assert.equal(r.status, 0, r.stderr);
    rmSync(path.join(F, 'out/stills'), { recursive: true, force: true });
    r = make(F, 'stills', '6'); assert.equal(r.status, 0, r.stderr);
    const probe = spawnSync('ffprobe', ['-v', 'error', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', path.join(F, 'out/stills', readdirSync(path.join(F, 'out/stills'))[0])], { encoding: 'utf8' });
    if (probe.status === 0) assert.equal(probe.stdout.trim(), '1080,1920');
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', aspect: '9:16', scenes: [{ shot: 'map', lines: ['地图'] }] }));
    r = make(F, 'build'); assert.equal(r.status, 2); assert.match(r.stderr, /竖屏（aspect 9:16）现在只支持字卡和自由画面幕/);
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', scenes: [{ shot: 'card', type: 'title', title: 't', dur: 2, sfx: [{ at: 0.5, kind: 'meow' }] }] }));
    r = make(F, 'build'); assert.equal(r.status, 2); assert.match(r.stderr, /sfx 的 kind「meow」不认识/);
    // 歌谣骨架
    const G = path.join(F, 'song'); r = spawnSync(process.execPath, [path.join(C, 'tools/new.mjs'), G, '--title', '拍手歌', '--form', 'song'], { encoding: 'utf8' }); assert.equal(r.status, 0, r.stderr);
    r = make(G, 'build'); assert.equal(r.status, 0, r.stdout + r.stderr); assert.match(r.stdout, /风格卡 lyric/);
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('11-03 豆包工作暴露的：图标名漏写 check 报出来；改了 scene.js 再看图会先自动 build；折行时问号不单独成行；new.mjs --help 不建目录', () => {
  const F = tmp();
  try {
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', look: 'papercut', scenes: [{ shot: 'free', id: 'a', lines: ['墙上的钟走得飞快'] }] }));
    writeFileSync(path.join(F, 'scene.js'), "FILM.scene('a', (u) => { KIT.icons.icon(FILM.ctx, 300, 300, 170, { time: [9, 0] }); KIT.icons.icon(FILM.ctx, 'tv', 960, 540, 220, { face: { mood: 'angry' }, limbs: { t: u } }); });");
    let r = make(F, 'build'); assert.equal(r.status, 0, r.stderr);
    make(F, 'check');
    assert.match(readFileSync(path.join(F, 'out/check.md'), 'utf8'), /积木调用写错：icons\.icon\(ctx, 图标名/);
    writeFileSync(path.join(F, 'scene.js'), "FILM.scene('a', (u) => { KIT.icons.icon(FILM.ctx, 'clock', 300, 300, 170, { time: [9, 0] }); });");
    r = make(F, 'stills', '1'); assert.equal(r.status, 0, r.stderr); assert.match(r.stdout, /scene\.js 比上次 build 新，先自动 build/);
    make(F, 'check'); assert.doesNotMatch(readFileSync(path.join(F, 'out/check.md'), 'utf8'), /积木调用写错/);
    // 折行（浏览器脚本里的函数，截出来单独测）
    const src = readFileSync(path.join(C, 'kits/shots.js'), 'utf8'), a = src.indexOf('  const CLOSE'), b = src.indexOf('    return out;\n  }', a) + '    return out;\n  }'.length;
    const wrap = new Function(src.slice(a, b) + '\nreturn wrap;')(), show = (t, m) => wrap(t, m).map(l => l.join('')).join('|');
    assert.equal(show('今天，你被时间窃贼偷走了多少分钟？', 15), '今天，你被时间窃贼|偷走了多少分钟？');
    assert.equal(show('病毒闯进身体，会发生什么？', 12), '病毒闯进身体，会发生什么？');
    assert.equal(show('第一句\n第二句', 10), '第一句|第二句');
    const h = spawnSync(process.execPath, [path.join(C, 'tools/new.mjs'), '--help'], { cwd: F, encoding: 'utf8' });
    assert.equal(h.status, 0); assert.match(h.stdout, /新建一个片子目录/); assert.ok(!existsSync(path.join(F, '--help')));
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('FILM.text 的对齐、基线生效（右对齐贴右边的角标不出界）；字卡里一个字一个字画、和别的词共用字的词也认得出（11-03 豆包工作《圆锥曲线简史》）', () => {
  const F = tmp();
  try {
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', look: 'gold', rules: { must_show: ['圆锥曲线论', '示意动画'], cps: 0.5 }, scenes: [
      { shot: 'card', type: 'words', words: ['椭圆', '抛物线', '双曲线'], sub: '阿波罗尼奥斯《圆锥曲线论》正式命名', lines: ['阿波罗尼奥斯命名了它们'] },
      { shot: 'free', id: 'a', lines: ['先不说“别哭了”。'] }] }));
    writeFileSync(path.join(F, 'scene.js'), "FILM.scene('a', (u) => { FILM.text('示意动画', 1800, 1000, { size: 26, align: 'right' }); FILM.text('居中', 960, 540 + u, { size: 60 }); });");
    const r = make(F, 'build'); assert.equal(r.status, 0, r.stderr);
    make(F, 'check');
    const md = readFileSync(path.join(F, 'out/check.md'), 'utf8');
    assert.match(md, /✓ 画面上必须出现「圆锥曲线论」/); assert.match(md, /✓ 画面上必须出现「示意动画」/);
    assert.doesNotMatch(md, /「示意动画」出了安全区/);
    assert.match(md, /“先不说“别哭了”。” 6 字 \/ [\d.]+ 秒 = 每秒/);   // 字速只数念出来的字，引号句号不算（11-03《接纳情绪》）
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('体检：频繁闪白、描边太粗的小字报出来；外层透明度为 0 时 FILM.text 不画；推拉带出去的贴边字不算出安全区', () => {
  const F = tmp();
  try {
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: '闪', theme: 'paper', voice: false, scenes: [
      { shot: 'free', id: 'comic', lines: ['第一格画面', '第二格画面', '第三格画面', '第四格画面'], hold: 2 }] }));
    writeFileSync(path.join(F, 'scene.js'), `const { ctx, W, H } = FILM;
FILM.scene('comic', u => {
  for (let i = 0; i < 8; i++) { ctx.fillStyle = i % 2 ? '#1b1b2f' : '#ff4f8b'; ctx.fillRect(i * 240, 160, 240, 700); }
  if (u % 1.5 < 0.45) { ctx.fillStyle = 'rgba(255,255,255,0.92)'; ctx.fillRect(0, 0, W, H); }   // 每 1.5 秒闪白一次
  ctx.font = '900 34px sans-serif'; ctx.fillStyle = '#fff'; ctx.fillText('岳阳楼记', 300, 120); ctx.lineWidth = 10; ctx.strokeStyle = '#222'; ctx.strokeText('岳阳楼记', 300, 120);
  ctx.save(); ctx.globalAlpha = 0; FILM.text('不该露出来', 960, 540, { size: 60 }); ctx.restore();
  FILM.text('看得见', 960, 300, { size: 60 }); FILM.text('贴边的字', 92, 540, { size: 40, align: 'left' });
});
`);
    const r = make(F, 'build'); assert.equal(r.status, 0, r.stdout + r.stderr);
    make(F, 'check');
    const md = readFileSync(path.join(F, 'out/check.md'), 'utf8');
    assert.match(md, /画面频繁闪白或闪黑/); assert.match(md, /「岳阳楼记」34 像素，描边 10 像素（填色后再描）/);
    assert.doesNotMatch(md, /「贴边的字」出了安全区/); assert.doesNotMatch(md, /「看得见」.*描边/);
    const texts = JSON.parse(readFileSync(path.join(F, 'out/probe.json'), 'utf8')).texts.map(x => x.s);
    assert.ok(texts.includes('看得见') && !texts.includes('不该露出来'), texts.join(','));
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('响度：BS.1770 实现对得上标准（两声道 -20 dBFS 的 997 Hz 正弦 = -20 LUFS），混音对到目标响度', async () => {
  const { loudness, mix, writeWav } = await import(path.join(C, 'engine/audio.mjs'));
  const sr = 48000, n = sr * 5, L = new Float32Array(n);
  for (let i = 0; i < n; i++) L[i] = 0.1 * Math.sin(2 * Math.PI * 997 * i / sr);
  assert.ok(Math.abs(loudness(L, L, sr) + 20) < 0.2, `测得 ${loudness(L, L, sr)}`);
  const F = tmp();
  try {
    const mus = path.join(F, 'm.wav'); writeWav(mus, sr, L, L);
    const r = mix({ out: path.join(F, 'out.wav'), duration: 5, music: mus, lufs: -14 });
    assert.ok(Math.abs(r.lufs + 14) < 0.3, `混音后 ${r.lufs}`);
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('活停和内容约束：静止的字卡关掉 drift 会报画面停住、默认不报；rules 逐条核对；配色写错报出来', () => {
  const F = tmp();
  const film = (o = {}) => writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: '测试', theme: 'cinema', ...o, scenes: [
    { shot: 'card', type: 'question', text: '月亮为什么跟着人走？', lines: ['月亮为什么跟着人走'], hold: 6 },
    { shot: 'card', type: 'stat', value: '38 万公里', label: '地球到月亮', lines: ['月亮离我们很远'] }] }));
  try {
    film({ drift: 0, theme: 'paper' });   // paper 没有飘动的光斑，静止的字卡真的不动
    let r = make(F, 'build'); assert.equal(r.status, 0, r.stderr);
    make(F, 'check');
    assert.match(readFileSync(path.join(F, 'out/check.md'), 'utf8'), /画面停住 \d+%（连续 2 秒以上/);
    film({ rules: { must: ['月亮', '38 万公里'], must_show: ['地球到月亮'], never: ['太阳'], order: ['跟着人走', '很远'], max_line: 12, length: [1, 3] } });
    r = make(F, 'build'); assert.equal(r.status, 0, r.stderr);
    make(F, 'check');
    const md = readFileSync(path.join(F, 'out/check.md'), 'utf8');
    assert.doesNotMatch(md, /画面停住 \d+%（连续 2 秒以上/);
    assert.match(md, /✓ 必须出现「38 万公里」：画面上有/); assert.match(md, /✓ 画面上必须出现「地球到月亮」/); assert.match(md, /✓ 不能出现「太阳」/);
    assert.match(md, /✓ 先后顺序/); assert.match(md, /✗ 片长 1–3 秒/);
    assert.ok(JSON.parse(readFileSync(path.join(F, 'out/rules.json'), 'utf8')).length === 7);
    // 同一幕里先后蹦出来的两个词：按各自出现的时刻排先后，不按整幕第一个字（11-03 豆包工作《病毒闯关记》误报）
    const two = (order) => writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: '测试', theme: 'paper', rules: { order }, scenes: [
      { shot: 'card', type: 'words', words: ['黏膜', '吞噬', '组织液'], beat: 0.8, lines: ['病毒一路往里闯'] }] }));
    two(['黏膜', '吞噬', '组织液']); r = make(F, 'build'); assert.equal(r.status, 0, r.stderr); make(F, 'check');
    assert.match(readFileSync(path.join(F, 'out/check.md'), 'utf8'), /✓ 先后顺序：黏膜 → 吞噬 → 组织液/);
    two(['组织液', '黏膜']); make(F, 'build'); make(F, 'check');
    assert.match(readFileSync(path.join(F, 'out/check.md'), 'utf8'), /✗ 先后顺序：组织液 → 黏膜/);
    film({ palette: { bg: 'red', accent: '#12345' }, rules: { must: '月亮', foo: 1 } });
    r = make(F, 'build'); assert.equal(r.status, 2);
    assert.match(r.stderr, /palette.bg 要写 #RRGGBB/); assert.match(r.stderr, /rules 里不认识「foo」/); assert.match(r.stderr, /rules.must 要写成一串文字/);
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('风格卡：一览示例在剪纸、课件线框、动态字三张卡下都能编译出图；新字卡和新积木不报错；look 写错报出来；卡点和自动时长', () => {
  const F = tmp();
  try {
    const base = JSON.parse(readFileSync(path.join(C, 'examples/looks-gallery/film.json'), 'utf8'));
    writeFileSync(path.join(F, 'scene.js'), readFileSync(path.join(C, 'examples/looks-gallery/scene.js'), 'utf8'));
    for (const look of ['papercut', 'glowline', 'punch']) {
      writeFileSync(path.join(F, 'film.json'), JSON.stringify({ ...base, look }));
      let r = make(F, 'build'); assert.equal(r.status, 0, look + ' build\n' + r.stdout + r.stderr);
      const html = readFileSync(path.join(F, '.shots/free/film.html'), 'utf8');
      for (const k of ['looks.js', 'people.js', 'type.js', 'icons.js', 'bio.js', 'lab.js', 'phys.js', 'nature.js', 'fx.js']) assert.ok(html.includes('kits/' + k), look + ' 缺 ' + k);
      assert.ok(html.includes(`"look":"${look}"`), look + ' 时间轴里没有风格卡');
      r = make(F, 'stills', '1.5', '5', '9', '13', '18', '22.5', '27', '32', '37', '42', '46'); assert.equal(r.status, 0, look + ' stills\n' + r.stdout + r.stderr);
    }
    // 卡点：bpm 100（0.6 秒一拍）时 count 字卡的长度按整拍算；不写 dur 的 words 自动定长
    const TL = JSON.parse(readFileSync(path.join(F, 'out/timeline.json'), 'utf8'));
    const seg = id => TL.segs.find(s => s.id === id), len = s => (s.f1 - s.f0) / 30;
    assert.ok(len(seg('card4')) >= 4.6 && len(seg('card4')) <= 6, 'count 字卡长度 ' + len(seg('card4')));
    assert.ok(len(seg('card2')) > 2.5, 'words 字卡自动定长 ' + len(seg('card2')));
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ ...base, look: 'neon' }));
    const r = make(F, 'build'); assert.equal(r.status, 2); assert.match(r.stderr, /look 没有「neon」/);
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('第四批：十七张新卡下一览示例都能编译（六张出静帧）；新积木自动带上；带滤镜的卡带上 brush；水墨带山水；测验卡、配乐写错报出来', () => {
  const F = tmp();
  try {
    const base = JSON.parse(readFileSync(path.join(C, 'examples/looks-gallery4/film.json'), 'utf8'));
    writeFileSync(path.join(F, 'scene.js'), readFileSync(path.join(C, 'examples/looks-gallery4/scene.js'), 'utf8'));
    const looks = ['flat', 'photo', 'tech', 'woodcut', 'guofeng', 'watercolor', 'sketch', 'silhouette-dusk', 'silhouette-night', 'healing', 'noir', 'manim:fourier', 'comic', 'iso:sand', 'checkin', 'cobalt', 'blueprint', 'ink:liubai'];
    const stills = new Set(['woodcut', 'silhouette-dusk', 'manim:fourier', 'comic', 'cobalt', 'ink:liubai']);
    for (const look of looks) {
      writeFileSync(path.join(F, 'film.json'), JSON.stringify({ ...base, look }));
      let r = make(F, 'build'); assert.equal(r.status, 0, look + ' build\n' + r.stdout + r.stderr);
      const html = readFileSync(path.join(F, '.shots/free/film.html'), 'utf8');
      for (const k of ['chem.js', 'mech.js', 'algo.js', 'section.js', 'quiz.js', 'silhouette.js', 'construct.js', 'comic.js', 'shanshui.js', 'iso.js', 'annot.js']) assert.ok(html.includes('kits/' + k), look + ' 缺 ' + k);
      if (look === 'woodcut' || look === 'cobalt') assert.ok(html.includes('kits/brush.js') && html.includes(`"style":"${look === 'woodcut' ? 'woodcut' : 'cyanotype'}"`), look + ' 要带整帧滤镜');
      if (stills.has(look)) { r = make(F, 'stills', '2', '37.5'); assert.equal(r.status, 0, look + ' stills\n' + r.stdout + r.stderr); }
    }
    // 水墨升级：没用山水积木的片子也带上（字卡底下铺远山）
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', look: 'ink', scenes: [{ shot: 'card', type: 'title', title: '江雪', dur: 2 }] }));
    let r = make(F, 'build'); assert.equal(r.status, 0, r.stderr); assert.ok(readFileSync(path.join(F, '.shots/free/film.html'), 'utf8').includes('kits/shanshui.js'), '水墨卡要带山水积木');
    // 测验卡：选项数、答案、填空的空、配乐路子写错都报出来
    const bad = [[{ shot: 'card', type: 'quiz', q: '哪个对？', options: ['甲', '乙', '丙', '丁', '戊'], answer: 0 }, /选择题写 2–4 个选项/],
      [{ shot: 'card', type: 'quiz', q: '哪个对？', options: ['甲', '乙'], answer: 'C' }, /answer 要指到一个选项/],
      [{ shot: 'card', type: 'quiz', q: '水的化学式是什么', answer: 'H2O' }, /填空题的 q 里用 ___ 标出空/]];
    for (const [sc, re] of bad) { writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', scenes: [sc] })); r = make(F, 'build'); assert.equal(r.status, 2, JSON.stringify(sc)); assert.match(r.stderr, re); }
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', look: { preset: 'flat', music: 'rock' }, scenes: [{ shot: 'card', type: 'title', title: 't', dur: 2 }] }));
    r = make(F, 'build'); assert.equal(r.status, 2); assert.match(r.stderr, /music「rock」没有/);
    // 测验卡有旁白时自动在旁白后留 3.5 秒（倒计时 + 揭晓）
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', voice: false, scenes: [{ shot: 'card', type: 'quiz', q: '一年有几个季节？', options: ['两个', '四个'], answer: 1, lines: ['一年有几个季节？'] }] }));
    r = make(F, 'build'); assert.equal(r.status, 0, r.stderr);
    const tl = JSON.parse(readFileSync(path.join(F, 'out/timeline.json'), 'utf8')), seg = tl.segs[0];
    assert.ok((seg.f1 - seg.f0) / tl.fps > 4.5, '测验卡要留出想一想的时间 ' + (seg.f1 - seg.f0) / tl.fps);
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('讲题测试暴露的：{变量} 在字卡、自由画面的字幕和配音里也换成数，没算出来的报出来；变量名不算字数', () => {
  const F = tmp();
  try {
    writeFileSync(path.join(F, 'scene.js'), "FILM.scene('a', (u) => {});");
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', voice: false, derive: { vars: { heads: '8', all2: 'heads*2', lack: '26-all2', rabbit: 'lack/(4-2)' } },
      scenes: [{ shot: 'free', id: 'a', lines: ['还差26减{all2}，{lack}只。', '所以兔有{rabbit}只，鸡有{=heads-rabbit}只。'] }, { shot: 'card', type: 'question', text: '兔有几只？', lines: ['换{rabbit}次就够了'] }] }));
    let r = make(F, 'build'); assert.equal(r.status, 0, r.stdout + r.stderr);
    const tl = JSON.parse(readFileSync(path.join(F, 'out/timeline.json'), 'utf8')), texts = tl.lines.map(l => l.text);
    assert.deepEqual(texts, ['还差26减16，10只。', '所以兔有5只，鸡有3只。', '换5次就够了']);
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', voice: false, scenes: [{ shot: 'free', id: 'a', lines: ['兔有{rabbit}只'] }] }));
    r = make(F, 'build'); assert.equal(r.status, 2); assert.match(r.stderr, /\{rabbit\} 没算出来/);
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('讲题：原题卡、竖式、线段图、黑板卡能编译出图；竖式算对；题干里找不到的划线词、指不到的选项、写错的竖式都报出来；new.mjs 有讲题骨架', () => {
  const F = tmp();
  try {
    writeFileSync(path.join(F, 'scene.js'), '');
    writeFileSync(path.join(F, 'film.json'), readFileSync(path.join(C, 'examples/solve-demo/film.json'), 'utf8'));
    let r = make(F, 'build'); assert.equal(r.status, 0, r.stdout + r.stderr); assert.match(r.stdout, /风格卡 chalk/);
    const html = readFileSync(path.join(F, '.shots/free/film.html'), 'utf8');
    for (const k of ['column.js', 'segment.js', 'quiz.js']) assert.ok(html.includes('kits/' + k), '缺 ' + k);
    r = make(F, 'stills', '6', '16', '21', '57'); assert.equal(r.status, 0, r.stderr);
    // 竖式的算法（页面脚本，截出来单独算）
    const src = readFileSync(path.join(C, 'kits/column.js'), 'utf8'), win = { FILM: { rgba: x => x, clamp: (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), sm: x => x, col: () => ({}), text: () => {} }, KIT: {} };
    new Function('window', src)(win); const Cl = win.KIT.column;
    assert.equal(Cl.plan('÷', 547, 64).q, '8'); assert.equal(Cl.plan('÷', 547, 64).rem, 35);
    assert.equal(Cl.plan('÷', 618, 6).q, '103'); assert.equal(Cl.plan('×', 352, 16).r, 5632); assert.deepEqual(Cl.plan('+', 457, 368).marks, [1, 1, 0]); assert.deepEqual(Cl.plan('-', 503, 268).marks, [1, 1, 0]);
    const bad = [[{ shot: 'card', type: 'problem', stem: '笼子里有鸡和兔', hl: [{ w: '八个头' }], dur: 3 }, /hl 里的「八个头」在题干里找不到/],
      [{ shot: 'card', type: 'problem', stem: '选一项', options: ['甲', '乙'], answer: 'C', dur: 3 }, /answer「C」指不到选项/],
      [{ shot: 'card', type: 'column', op: '%', a: 5, b: 2 }, /竖式 op 写/],
      [{ shot: 'card', type: 'column', op: '÷', a: 5.5, b: 2 }, /非负整数/],
      [{ shot: 'card', type: 'segments', rows: [{ label: '甲', parts: [{ text: '?' }] }] }, /v 要写正数/],
      [{ shot: 'card', type: 'problem', stem: '选一项', options: ['甲', '乙'], strike: [{ i: 'A', why: '这条理由写得太长了一行根本放不下去啊啊' }], dur: 3 }, /超过 16 个字/]];
    // 11-03 豆包工作三条讲题片：题干里写了 \n，排版时漏掉换行符，从换行处起每个字错一位（叠字、行首标点、结尾的“）”丢了）
    const shotsSrc = readFileSync(path.join(C, 'kits/shots.js'), 'utf8'), layoutStem = new Function(shotsSrc.match(/function layoutStem[\s\S]*?\n {2}}\n/)[0] + '; return layoutStem;')();
    const fake = { measureText: s => ({ width: [...s].reduce((w, ch) => w + (/[\x00-\x7f]/.test(ch) ? 10 : 20), 0) }) }, stem = '如图，AB=AC，\n点D在AC上（ ）', L = layoutStem(fake, stem, 1000, 20, 32);
    assert.equal(L.pos.length, [...stem].length); assert.ok(L.pos.every(Boolean)); assert.deepEqual(L.pos[[...stem].indexOf('点')].slice(0, 2), [0, 32]); assert.equal(L.h, 64);
    // 推导幕跟风格卡的底（黑板片子不再跳成暗金的深蓝）
    writeFileSync(path.join(F, 'facts.md'), readFileSync(path.join(C, 'examples/unified-circle/facts.md'), 'utf8'));
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', look: 'chalk', voice: false, derive: { textbook: '人教版初中物理 八年级 浮力' }, scenes: [{ shot: 'derive', id: 'f', type: 'formula', lines: ['漂浮时，冰受到的浮力等于它的重力'], steps: [{ tex: 'F=G', line: 1 }] }] }));
    r = make(F, 'build'); assert.equal(r.status, 0, r.stdout + r.stderr);
    assert.equal(JSON.parse(readFileSync(path.join(F, '.shots/derive/story.json'), 'utf8')).lookBg.id, 'chalk');
    for (const [sc, re] of bad) { writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', scenes: [sc] })); r = make(F, 'build'); assert.equal(r.status, 2, JSON.stringify(sc)); assert.match(r.stderr, re); }
    const G = path.join(F, 'solve'); r = spawnSync(process.execPath, [path.join(C, 'tools/new.mjs'), G, '--title', '鸡兔同笼', '--form', 'solve'], { encoding: 'utf8' }); assert.equal(r.status, 0, r.stderr);
    const sk = JSON.parse(readFileSync(path.join(G, 'film.json'), 'utf8')); assert.equal(sk.look, 'chalk'); assert.ok(sk.scenes.some(s => s.type === 'problem') && sk.scenes.some(s => s.type === 'column'));
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('漏读、拖音：同一个声音某句明显比平时快或慢，check 报出来（代替会在用户飞书里生成文档的转写核对）', async () => {
  const { writeWav } = await import(path.join(C, 'engine/audio.mjs'));
  const F = tmp(), sr = 16000;
  const L = ['地震时会产生两种波动', '纵波跑得快先到达地面', '横波跑得慢随后才到达', '纵波让地面上下颠簸着', '横波让地面左右晃动着', '先颠后晃就是天然警报'];
  const secs = [2.5, 2.5, 1.1, 2.5, 4.5, 2.5];   // 第 3 句像吞了字，第 5 句像拖了音
  try {
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', scenes: [{ shot: 'card', type: 'points', id: 'a', items: ['纵波', '横波'], lines: L }] }));
    mkdirSync(path.join(F, 'voice'), { recursive: true });
    L.forEach((t, i) => { const n = Math.round(sr * secs[i]), x = new Float32Array(n); for (let k = 0; k < n; k++) x[k] = 0.3 * Math.sin(2 * Math.PI * 220 * k / sr); writeWav(path.join(F, 'voice', `l${i}.wav`), sr, x); });
    writeFileSync(path.join(F, 'voice/manifest.json'), JSON.stringify(L.map((t, i) => ({ text: t, who: '', file: `l${i}.wav` }))));
    let r = make(F, 'build'); assert.equal(r.status, 0, r.stdout + r.stderr);
    make(F, 'check'); const md = readFileSync(path.join(F, 'out/check.md'), 'utf8');
    assert.match(md, /“横波跑得慢随后才到达” 只念了 1\.\d 秒[^\n]*可能吞字或漏读/);
    assert.match(md, /“横波让地面左右晃动着” 念了 4\.\d 秒[^\n]*可能多读、拖音/);
    assert.doesNotMatch(md, /“地震时会产生两种波动”[^\n]*(吞字|拖音)/);
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('自查熔断：同一个小问题查到第 3 次挪到“先放下的”、不再挡出片；缺画面这类硬问题照样要改', async () => {
  const F = tmp();
  try {
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: '熔断', voice: false, length: 30, scenes: [{ shot: 'card', type: 'title', title: '熔断', dur: 3 }] }));
    let r = make(F, 'build'); assert.equal(r.status, 0, r.stderr);
    for (let i = 1; i <= 2; i++) { r = make(F, 'check'); assert.equal(r.status, 1, `第 ${i} 次应该还算要处理的`); assert.match(r.stdout, /## 要处理的（1）[\s\S]*片长 3\.0 秒，要求约 30 秒/); }
    r = make(F, 'check'); assert.equal(r.status, 0, r.stdout); assert.match(r.stdout, /## 先放下的（1）[\s\S]*片长 3\.0 秒[^\n]*（第 3 次）/); assert.match(r.stdout, /要处理的：没有了/);
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: '熔断', voice: false, scenes: [{ shot: 'free', id: 'gone', dur: 2 }] }));
    writeFileSync(path.join(F, 'scene.js'), "FILM.scene('other', u => {});");
    r = make(F, 'build'); assert.equal(r.status, 0, r.stderr);
    for (let i = 0; i < 3; i++) r = make(F, 'check');
    assert.equal(r.status, 1); assert.match(r.stdout, /## 要处理的（\d）[\s\S]*幕 gone 是自由画面/);
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('水墨积木：减笔古人 11 种身份、9 种姿势都能画，君王和老者一眼分得开；水墨卡自动带上 ink.js；古代题材不再指向漫画卡', async () => {
  const F = tmp();
  try {
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: '古人', voice: false, look: 'ink', scenes: [{ shot: 'free', id: 'people', dur: 2 }] }));
    writeFileSync(path.join(F, 'scene.js'), `const { ctx } = FILM, I = KIT.ink;
FILM.scene('people', u => {
  Object.keys(I.ROLES).forEach((r, i) => I.figure(ctx, 100 + i * 170, 520, 0.9, { role: r, t: u }));
  ['stand', 'walk', 'bow', 'point', 'raise', 'angry', 'kneel', 'sit', 'kowtow'].forEach((p, i) => I.figure(ctx, 140 + i * 200, 1000, 0.8, { role: 'elder', pose: p, sword: p === 'raise' ? 'drawn' : false, t: u }));
  I.splash(ctx, 1800, 120, 60, { k: 1 }); I.rays(ctx, 960, 540, { k: 0.3, n: 8 }); I.moon(ctx, 120, 120, 40);
  I.figure(ctx, 700, 1000, 2.2, { role: 'king', t: u }); I.figure(ctx, 1100, 1000, 2.2, { role: 'elder', t: u });
});`);
    let r = make(F, 'build'); assert.equal(r.status, 0, r.stdout + r.stderr);
    assert.match(readFileSync(path.join(F, '.shots/free/film.html'), 'utf8'), /kits\/ink\.js/);
    r = make(F, 'stills', '1.0'); assert.equal(r.status, 0, r.stdout + r.stderr); assert.match(r.stdout, /出了 1 张/);
    // 君王（冕旒、深色袍）和老者（白发、浅袍）放大后同一块区域的像素差得多
    const crop = x => spawnSync('ffmpeg', ['-v', 'error', '-i', path.join(F, 'out/stills/t_0001.00.jpg'), '-vf', `crop=200:420:${x}:300,scale=50:105`, '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], { maxBuffer: 1e6 }).stdout;
    const a = crop(600), b = crop(1000); let d = 0; for (let i = 0; i < a.length; i++) d += Math.abs(a[i] - b[i]);
    assert.ok(d / a.length > 12, '君王和老者太像：平均差 ' + (d / a.length).toFixed(1));
  } finally { rmSync(F, { recursive: true, force: true }); }
  const looks = readFileSync(path.join(C, 'references/looks.md'), 'utf8');
  assert.match(looks, /文言课文、古代历史故事[^\n]*`ink`/);
  assert.match(looks, /现代课文故事、成语、科学家故事 \| `comic`/);
});

test('电影感 3D：cine() 接上辉光、景深、暗角、宽银幕黑边，软件显卡下能出图，颗粒按 t 取（同一时刻两次一样）', async () => {
  const F = tmp();
  try {
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: '试镜', voice: false, scenes: [{ shot: 'free', id: 'glow3d', dur: 2 }] }));
    writeFileSync(path.join(F, 'scene.js'), `import * as THREE from 'three';
import { cine, glow } from './lib/three/jsm/c2v/cine.js';
const { ctx, W, H } = FILM;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); renderer.setPixelRatio(1); renderer.setSize(W, H, false);
const scene = new THREE.Scene(); scene.background = new THREE.Color('#04060c');
const camera = new THREE.PerspectiveCamera(35, W / H, 0.1, 100); camera.position.set(0, 1, 8); camera.lookAt(0, 0, 0);
const C = cine(renderer, scene, camera, { bloom: 0.7, dof: { focus: 8 }, bars: 0.1 });
const ball = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), new THREE.MeshStandardMaterial({ color: '#ff6650', emissive: '#ff2a10', emissiveIntensity: 2 })); scene.add(ball, glow('#7fd4ff', 3));
FILM.scene('glow3d', u => { ball.position.x = u - 1; C.render(u); ctx.drawImage(renderer.domElement, 0, 0); });`);
    let r = make(F, 'build'); assert.equal(r.status, 0, r.stdout + r.stderr);
    r = make(F, 'stills', '1.0'); assert.equal(r.status, 0, r.stdout + r.stderr); assert.match(r.stdout, /出了 1 张/);
    const px = spawnSync('ffmpeg', ['-v', 'error', '-i', path.join(F, 'out/stills/t_0001.00.jpg'), '-vf', 'scale=96:54', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], { maxBuffer: 1e6 }).stdout;
    const row = y => { let s = 0; for (let x = 0; x < 96; x++) s += px[y * 96 + x]; return s / 96; };
    assert.ok(row(1) < 8 && row(52) < 8, `黑边 ${row(1)} ${row(52)}`);   // 上下 10% 是黑边
    assert.ok(px[27 * 96 + 48] > 150, '中间发光的球 ' + px[27 * 96 + 48]);
    const a = readFileSync(path.join(F, 'out/stills/t_0001.00.jpg'));
    r = make(F, 'stills', '1.0'); assert.equal(r.status, 0, r.stderr); assert.ok(a.equals(readFileSync(path.join(F, 'out/stills/t_0001.00.jpg'))), '同一时刻两次渲染不一样');
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('第五批：讲师卡、照片卡、截图教程卡、歌词卡、骨骼动画、动作人偶、小鸟、撕纸能出图；用户给的歌曲当配乐；写错的报出来', async () => {
  const { writeWav, readWav } = await import(path.join(C, 'engine/audio.mjs'));
  const F = tmp();
  try {
    const E = path.join(C, 'examples/kits-batch5');
    for (const f of ['film.json', 'scene.js']) writeFileSync(path.join(F, f), readFileSync(path.join(E, f), 'utf8'));
    mkdirSync(path.join(F, 'assets'), { recursive: true }); for (const f of readdirSync(path.join(E, 'assets'))) writeFileSync(path.join(F, 'assets', f), readFileSync(path.join(E, 'assets', f)));
    let r = make(F, 'build'); assert.equal(r.status, 0, r.stdout + r.stderr);
    const html = readFileSync(path.join(F, '.shots/free/film.html'), 'utf8');
    for (const k of ['rig2d.js', 'body2d.js', 'people.js', 'character2d.js', 'paper.js']) assert.ok(html.includes('kits/' + k), '缺 ' + k);
    r = make(F, 'stills', '3', '8.5', '18.5', '28', '35', '45', '50', '56'); assert.equal(r.status, 0, r.stderr);
    // 用户给的歌曲：截到片长、转成立体声当配乐
    const sr = 22050, x = new Float32Array(sr * 90); for (let i = 0; i < x.length; i++) x[i] = 0.2 * Math.sin(2 * Math.PI * 330 * i / sr);
    writeWav(path.join(F, 'assets/song.wav'), sr, x);
    const film = JSON.parse(readFileSync(path.join(F, 'film.json'), 'utf8')); film.music = { file: 'assets/song.wav', start: 2 }; writeFileSync(path.join(F, 'film.json'), JSON.stringify(film));
    r = make(F, 'build'); assert.equal(r.status, 0, r.stdout + r.stderr);
    const mus = readWav(path.join(F, 'out/music.wav')); assert.equal(mus.chs.length, 2); assert.ok(Math.abs(mus.chs[0].length / mus.sr - 58.2) < 1, String(mus.chs[0].length / mus.sr));
    // 写错的报出来
    const bad = [[{ shot: 'card', type: 'presenter', dur: 3 }, /讲师卡要写 items/],
      [{ shot: 'card', type: 'photos', images: ['assets/没有.jpg'], dur: 3 }, /第 1 张照片 assets\/没有\.jpg 不存在/],
      [{ shot: 'card', type: 'photos', images: ['assets/sparrow.jpg'], fx: 'spin', dur: 3 }, /fx 写 fade/],
      [{ shot: 'card', type: 'screens', steps: [{ img: 'assets/screen1.jpg', click: [1] }], dur: 3 }, /click 要写 \[x, y\]/],
      [{ shot: 'card', type: 'lyrics', items: ['一句', '两句'], times: [0], dur: 3 }, /times 要和 items 一样多/]];
    for (const [sc, re] of bad) { writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', scenes: [sc] })); r = make(F, 'build'); assert.equal(r.status, 2, JSON.stringify(sc)); assert.match(r.stderr, re); }
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', music: { file: 'assets/没有.mp3' }, scenes: [{ shot: 'card', type: 'title', title: 't', dur: 2 }] }));
    r = make(F, 'build'); assert.equal(r.status, 2); assert.match(r.stderr, /music 的音频 assets\/没有\.mp3 不存在/);
    // 动作人偶：拍点到位；骨骼动画：关键帧插值
    const win = { FILM: { clamp: (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), sm: k => k * k * (3 - 2 * k) }, KIT: { shots: { img: () => null } } };
    new Function('window', readFileSync(path.join(C, 'kits/body2d.js'), 'utf8'))(win); new Function('window', readFileSync(path.join(C, 'kits/rig2d.js'), 'utf8'))(win);
    const B = win.KIT.body, p = B.routine(1.6, [{ to: 'armsSide', beats: 1 }, { to: 'armsUp', beats: 1 }], { bpm: 120, start: 0 });
    assert.equal(p.armL[0], 172); assert.equal(B.routine(0.4, [{ to: 'armsSide', beats: 1 }], { bpm: 120 }).armR[0], 90);
    const k = win.KIT.rig.keys(1, [[0, { wing: 0 }], [2, { wing: 40, root: { dy: -20 } }]]); assert.equal(k.wing, 20); assert.equal(k.root.dy, -10);
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('平台配音开头的“内容由豆包AI生成”：认出来去掉，切句不再错位；片头画面写“本片由 AI 合成”', async () => {
  const { writeWav, readWav, aiLabelCut, aiLabelCuts, speak } = await import(path.join(C, 'engine/audio.mjs'));
  const F = tmp(), sr = 16000, tone = s => Array.from({ length: Math.round(sr * s) }, (_, i) => 0.3 * Math.sin(2 * Math.PI * 220 * i / sr)), gap = s => new Array(Math.round(sr * s)).fill(0);
  const clip = parts => Float32Array.from(parts.flat());
  // 平台的语音标识是同一段录音：0.335 秒静音 + 1.91 秒人声，再停一下（11-03 豆包工作实测）。lead 改开头静音，模拟剪过、转过格式
  const LBL = (lead = 0.335, len = 1.91) => [gap(lead), tone(len), gap(0.2)];
  const say = (cl, { lab = null, lead = 0.2, r = 0.3 } = {}) => clip([...(lab || [gap(lead)]), ...cl.flatMap(u => [tone(u * r), gap(0.25)])]);
  const T = cl => cl.map(u => '字'.repeat(u)).join('，');
  const near = (got, want) => got > want - 0.06 && got < want + 0.06;
  try {
    const L = ['十五从军征', '八十始得归', '道逢乡里人', '家中有阿谁'];
    const withLabel = clip([...LBL(), ...L.flatMap(t => [tone([...t].length * 0.3), gap(0.6)])]), noLabel = clip([gap(0.335), ...L.flatMap(t => [tone([...t].length * 0.3), gap(0.6)])]);
    assert.ok(near(aiLabelCut(withLabel, sr) / sr, 2.365), String(aiLabelCut(withLabel, sr) / sr));   // 切在正文前 80 毫秒
    assert.equal(aiLabelCut(noLabel, sr), -1);   // 开口时刻一样、第一句 1.5 秒：不是标识
    // 平台配的几段（声线、正文各不相同）：都认出来
    const mixed = [[7, 7, 7, 7], [4, 12], [6, 9, 7], [5, 10, 6]];
    for (const expect of [true, false]) aiLabelCuts(mixed.map(cl => ({ x: say(cl, { lab: LBL() }), sr, text: T(cl) })), { expect }).forEach((c, i) => assert.ok(near(c, 2.365), `expect=${expect} 第 ${i + 1} 段 ${c}`));
    // 老师自己录的、古诗句句一样长的：没有标识，都不去
    for (const expect of [true, false]) {
      assert.deepEqual(aiLabelCuts(mixed.map(cl => ({ x: say(cl), sr, text: T(cl) })), { expect }), [-1, -1, -1, -1]);
      assert.deepEqual(aiLabelCuts([0, 1, 2].map(() => ({ x: say([5, 5, 5, 5], { r: 0.4 }), sr, text: T([5, 5, 5, 5]) })), { expect }), [-1, -1, -1]);
    }
    // 开头静音被剪掉的（只剩 0.05 秒）：平台配的认；登记进来的只有一段时不认，几段都这样就认
    const cut1 = { x: say([6, 6], { lab: LBL(0.05) }), sr, text: T([6, 6]) };
    assert.ok(near(aiLabelCuts([cut1], { expect: true })[0], 0.05 + 1.91 + 0.2 - 0.08));
    assert.deepEqual(aiLabelCuts([cut1]), [-1]);
    assert.ok(aiLabelCuts([cut1, cut1, cut1]).every(c => near(c, 2.08)));
    // 平台换了标识（假设成 1.5 秒）：三段以上开头一样长、第一小句长短不一，当成新标识
    aiLabelCuts(mixed.map(cl => ({ x: say(cl, { lab: [gap(0.2), tone(1.5), gap(0.3)] }), sr, text: T(cl) })), { expect: true }).forEach((c, i) => assert.ok(c > 1.7 && c < 2.0, `新标识第 ${i + 1} 段 ${c}`));
    // speak 只按给的 skip 跳，不自己猜（切好的句子不会被误删开头）
    mkdirSync(path.join(F, 'voice'), { recursive: true }); writeWav(path.join(F, 'voice/one.wav'), sr, say([5, 5]));
    const sp0 = speak('八十始得归，道逢乡里人', { file: path.join(F, 'voice/one.wav') }); assert.ok(sp0.start < 0.25, String(sp0.start));
    const sp = speak('八十始得归，道逢乡里人', { file: path.join(F, 'voice/one.wav'), skip: 1.95 }); assert.ok(sp.start > 1.9 && sp.len < 1.8, JSON.stringify({ s: sp.start, l: sp.len }));
    // 一幕一段：先去标识再切，切出 4 句、第一句不含标识
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', scenes: [{ shot: 'card', type: 'points', id: 'a', items: ['一'], lines: L }] }));
    writeFileSync(path.join(F, 'pron.json'), JSON.stringify({ '阿谁': '阿shuí' }));
    let r = make(F, 'voices'); assert.equal(r.status, 0, r.stderr);
    const todo = JSON.parse(readFileSync(path.join(F, 'voice/todo.json'), 'utf8')); assert.match(todo[0].text, /阿shuí/); assert.equal(todo[0].lines[3].text, '家中有阿谁');   // 平台照 pron.json 念，登记仍按原文
    mkdirSync(path.join(F, 'voice/scenes'), { recursive: true }); writeWav(path.join(F, 'voice/scenes/a.wav'), sr, withLabel);
    r = make(F, 'voices', 'split'); assert.equal(r.status, 0, r.stderr); assert.match(r.stdout, /切好了：a/); assert.match(r.stdout, /去掉了 1 项/);
    const man = JSON.parse(readFileSync(path.join(F, 'voice/manifest.json'), 'utf8')); assert.equal(man.filter(e => L.includes(e.text) && e.nolabel).length, 4);
    const w0 = readWav(path.join(F, 'voice', man.find(e => e.text === L[0]).file)), first = w0.chs[0].length / w0.sr; assert.ok(first < 2.4, '第一句 ' + first + ' 秒');
    // 片头标识：编码时叠在右上角
    const fr = path.join(F, 'frames'); mkdirSync(fr);
    spawnSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', 'color=c=0x336699:s=640x360:d=2:r=10', path.join(fr, 'f_%05d.jpg')]);
    for (const f of readdirSync(fr)) { const m = f.match(/^f_(\d+)\.jpg$/); if (m) { const k = String(Number(m[1]) - 1).padStart(5, '0'); spawnSync('mv', [path.join(fr, f), path.join(fr, `f_${k}.jpg`)]); } }
    r = node(path.join(C, 'tools/encode.mjs'), fr, '10', '-', path.join(F, 'out.mp4'), '--label', '本片由 AI 合成'); assert.equal(r.status, 0, r.stdout + r.stderr); assert.match(r.stdout, /label: 'ok'/);
  } finally { rmSync(F, { recursive: true, force: true }); }
});

test('平台标识按波形认：后面紧接正文、在末尾、混着配乐都找得到，别的声音不误认；切好的句子里还有标识、两句开头是同一段录音，check 报硬错误（11-04 鸡兔同笼成片念了 3 次标识）', async () => {
  const { writeWav, readWav, aiLabelCut, findAiLabels, stripAiLabels } = await import(path.join(C, 'engine/audio.mjs'));
  const F = tmp(), sr = 16000, L = [...readWav(path.join(C, 'engine/assets/ai-label.wav')).chs[0]];   // 样本本身是 16 kHz
  let seed = 7; const rnd = () => { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296 - 0.5; };   // mulberry32：浮点乘法的线性同余会丢低位、很快循环
  const talk = s => Array.from({ length: Math.round(sr * s) }, (_, i) => rnd() * (0.6 + 0.4 * Math.sin(2 * Math.PI * 4 * i / sr)));   // 像说话的一段：调幅噪声，每次都不一样
  const gap = s => new Array(Math.round(sr * s)).fill(0), clip = parts => Float32Array.from(parts.flat());
  const near = (got, want, tol = 0.1) => got > want - tol && got < want + tol;
  try {
    // 标识后面紧接正文、没有停顿：旧的指纹认不出，比波形认得出，切在标识说完处
    const tight = clip([gap(0.337), L, talk(2.0), gap(0.6), talk(1.5)]);
    assert.equal(aiLabelCut(tight, sr), -1);
    const f1 = findAiLabels(tight, sr); assert.equal(f1.length, 1); assert.ok(near(f1[0].a, 0.317, 0.03) && f1[0].r > 0.95, JSON.stringify(f1));
    assert.ok(near(stripAiLabels(tight, sr).x.length / sr, 2.0 + 0.6 + 1.5), '去掉后 ' + stripAiLabels(tight, sr).x.length / sr);
    // 在末尾（11-04 模型以为的那种）切到底；混着配乐也找得到；不是标识的声音不误认
    const tail = stripAiLabels(clip([talk(2.0), gap(0.5), talk(1.5), gap(0.4), L, gap(0.3)]), sr);
    assert.equal(tail.spans.length, 1); assert.ok(near(tail.x.length / sr, 4.4), '末尾去掉后 ' + tail.x.length / sr);
    const music = x => x.map((v, i) => v + 0.08 * Math.sin(2 * Math.PI * 196 * i / sr) + 0.05 * Math.sin(2 * Math.PI * 293.7 * i / sr));
    assert.equal(findAiLabels(music(clip([talk(1), gap(0.3), L, talk(1)])), sr).length, 1);
    assert.deepEqual(findAiLabels(clip([gap(0.3), talk(3), gap(0.5), talk(2)]), sr), []);
    // 一幕一段、标识后面没有停顿：voices split 先去标识再切，切出来的句子里都没有标识
    const T = ['鸡兔同笼共有八个头', '我们先假设全是鸡'];
    writeFileSync(path.join(F, 'film.json'), JSON.stringify({ title: 't', scenes: [{ shot: 'card', type: 'points', id: 'a', items: ['一'], lines: T }] }));
    let r = make(F, 'voices'); assert.equal(r.status, 0, r.stderr);
    mkdirSync(path.join(F, 'voice/scenes'), { recursive: true });
    writeWav(path.join(F, 'voice/scenes/a.wav'), sr, clip([gap(0.337), L, talk(2.6), gap(0.9), talk(2.4), gap(0.3)]));
    r = make(F, 'voices', 'split'); assert.equal(r.status, 0, r.stderr); assert.match(r.stdout, /去掉了 1 项：a（开头）/);
    const man = JSON.parse(readFileSync(path.join(F, 'voice/manifest.json'), 'utf8')); assert.equal(man.length, 2);
    for (const e of man) { const w = readWav(path.join(F, 'voice', e.file)); assert.deepEqual(findAiLabels(w.chs[0], w.sr), [], e.text); }
    r = make(F, 'build'); assert.equal(r.status, 0, r.stdout + r.stderr);
    let TL = JSON.parse(readFileSync(path.join(F, 'out/timeline.json'), 'utf8')); assert.deepEqual([TL.voice.stray.length, TL.voice.same.length], [0, 0]);
    // 手工切串、标识留在切好的句子里：build 跳过这段（成片里听不到），check 报硬错误要重配
    writeWav(path.join(F, 'voice', man[0].file), sr, clip([gap(0.1), L, talk(1.0)]));
    r = make(F, 'build'); assert.equal(r.status, 0, r.stdout + r.stderr); assert.match(r.stdout, /1 句开头的平台 AI 标识语音已跳过/);
    TL = JSON.parse(readFileSync(path.join(F, 'out/timeline.json'), 'utf8')); assert.equal(TL.voice.stray.length, 1);
    for (let i = 0; i < 3; i++) r = make(F, 'check');   // 硬问题，查几次都不挪到“先放下的”
    assert.equal(r.status, 1); assert.match(readFileSync(path.join(F, 'out/check.md'), 'utf8'), /## 要处理的[\s\S]*“鸡兔同笼共有八个头” 的录音里有平台 AI 标识语音[^\n]*这句一句一配重新配/);
    // 平台换了一段样本里没有的标识：两句开头是同一段录音，也报
    const other = talk(1.9);
    writeWav(path.join(F, 'voice', man[0].file), sr, clip([gap(0.1), other, gap(0.15), talk(1.0)]));
    writeWav(path.join(F, 'voice', man[1].file), sr, clip([gap(0.1), other, gap(0.15), talk(1.2)]));
    r = make(F, 'build'); assert.equal(r.status, 0, r.stdout + r.stderr);
    TL = JSON.parse(readFileSync(path.join(F, 'out/timeline.json'), 'utf8')); assert.deepEqual([TL.voice.stray.length, TL.voice.same.length], [0, 1]);
    r = make(F, 'check'); assert.equal(r.status, 1); assert.match(readFileSync(path.join(F, 'out/check.md'), 'utf8'), /“鸡兔同笼共有八个头” 和 “我们先假设全是鸡” 开头是同一段录音/);
  } finally { rmSync(F, { recursive: true, force: true }); }
});
