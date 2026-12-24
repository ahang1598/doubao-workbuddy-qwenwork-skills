// 字幕说到哪，画面就到哪：路线在说到地名的那一句走到那里（同一句里按先后），没说到就尽早走完、后面几句停在目的地（等镜头到位、走太急会闪时晚一点到）；
// 写了 goLines 的照旧铺满那几句；年份框等字幕说到那一年再翻；插图卡、头像、小注没写第几句时，跟着说到它的那一句出来。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import path from 'node:path';
import { run, T, tmp, rm, writeJSON, png } from './helpers.mjs';

function film() {
  const dir = path.join(tmp('msf-sync-'), 'f');
  let r = run([T('new.mjs'), dir, '--title', '测试片', '--kind', 'journey', '--theme', 'ink']);
  assert.equal(r.code, 0, r.out);
  const P = (id, name, lon, lat) => ({ id, name, lon, lat, src: `Wikidata 测试 ${name}`, conf: 'checked', checked: true });
  writeJSON(path.join(dir, 'places.json'), { places: [P('changan', '长安', 108.94, 34.26), P('luoyang', '洛阳', 112.45, 34.62), P('jiangling', '江陵', 112.19, 30.35), P('yangzhou', '扬州', 119.42, 32.39)] });
  r = run([T('map/pack_map.mjs'), '--places', path.join(dir, 'places.json'), '--out', path.join(dir, 'mapdata.js')]);
  assert.equal(r.code, 0, r.out);
  mkdirSync(path.join(dir, 'assets/img'), { recursive: true });
  for (const id of ['dufu', 'sanjin']) writeFileSync(path.join(dir, `assets/img/${id}.png`), png(256, 256, (x, y) => [120 + (x % 40), 100 + (y % 50), 90, 255]));
  writeJSON(path.join(dir, 'assets.json'), { assets: ['dufu', 'sanjin'].map(id => ({ id, file: `assets/img/${id}.png`, kind: 'ai', ai: true, evidence: false, imagined: true, source: '测试', license: 'AI 生成' })) });
  writeFileSync(path.join(dir, 'facts.md'), '# 账本\n| 742 | 天宝元年 | 测试 | |\n');
  writeJSON(path.join(dir, 'story.json'), { title: '测试片', kind: 'journey', theme: 'ink', person: { name: '李白', token: '白', color: 'red', avatar: 'dufu' }, refs: ['《测试书》'], scenes: [
    { type: 'title' },
    { type: 'map', go: ['changan', 'luoyang', 'jiangling'], lines: ['他先在洛阳住了一阵子', '又一路南下到了江陵', '在那里写下了很多诗'],
      notes: [{ at: 'jiangling', text: '写诗' }], avatars: [{ at: 'luoyang', name: '杜甫', image: 'dufu' }] },
    { type: 'map', go: ['jiangling', 'yangzhou'], lines: ['他坐船顺流东下', '后来散尽了家财', '只留下一身诗名'], card: { type: 'scene', image: 'sanjin', cap: '散尽家财' } },
    { type: 'map', go: ['yangzhou', 'jiangling'], goLines: [1, 3], lines: ['他又逆流而上回去', '一路走一路写诗', '花了整整一年'] },
    { type: 'map', year: { year: 742, era: '天宝元年' }, go: ['jiangling', 'changan'], lines: ['先在山里隐居了几年', '天宝元年，他奉诏入京'] },
    { type: 'end' }] });
  return dir;
}

test('字幕说到哪，路线、年份、卡片、头像、小注就到哪；写了 goLines 照旧铺满；怎么走的按字幕猜；人物用头像', { timeout: 180000 }, () => {
  const dir = film();
  try {
    const r = run([T('make.mjs'), dir, 'check', 'qa']);
    const data = readFileSync(path.join(dir, 'story.data.js'), 'utf8'), st = JSON.parse(data.slice(data.indexOf('{'), data.lastIndexOf('}') + 1));
    const [, s1, s2, s3, s4] = st.scenes, L = s => s.lines;
    const inLine = (t, l) => t >= l.a && t <= l.b + 0.3;
    // 第 1 段：洛阳在第 1 句、江陵在第 2 句走到（不是等到最后一句）
    assert.ok(inLine(s1.map.go.at[1], L(s1)[0]), `洛阳该在第 1 句到：${s1.map.go.at[1]}`);
    assert.ok(inLine(s1.map.go.at[2], L(s1)[1]), `江陵该在第 2 句到：${s1.map.go.at[2]}`);
    assert.ok(s1.map.notes[0].t >= L(s1)[1].a, '小注“写诗”（江陵）等说到江陵那句再出');
    assert.ok(Math.abs(s1.avatars[0].t - (s1.map.go.at[1] + 0.2)) < 0.01, '头像（杜甫，没说到名字）等人物走到洛阳再出');
    // 第 2 段：一个地名都没说到：等镜头到位就走，路长的至少走两三秒（走太快人物标记会闪），不拖到最后一句；插图卡（散尽家财）跟着第 2 句出来
    assert.ok(s2.map.go.b < L(s2)[1].b && s2.map.go.b < L(s2)[2].a, `没说到地名：第 2 句结束前走到，不拖到最后一句，实际 ${s2.map.go.b}`);
    assert.ok(Math.abs(s2.card.t - (L(s2)[1].a + 0.2)) < 0.01, `插图卡跟着“后来散尽了家财”那句：${s2.card.t}`);
    // 第 3 段：goLines 铺满三句，照旧
    assert.equal(s3.map.go.at, undefined);
    assert.ok(s3.map.go.b > L(s3)[2].a, '写了 goLines：走满三句');
    // 第 4 段：年份框等“天宝元年”那句再翻
    assert.equal(s4.year.t, L(s4)[1].a);
    // 怎么走的：按字幕猜（坐船顺流 → 舟行，奉诏入京 → 奉诏），游历不挂标签；人物头像是 AI 图：记成“AI 想象”
    assert.deepEqual([s1.map.go.by, s1.map.go.how], ['walk', undefined]);
    assert.deepEqual([s2.map.go.by, s2.map.go.how], ['boat', '舟行']);
    assert.deepEqual([s4.map.go.by, s4.map.go.how], ['summon', '奉诏']);
    assert.equal(st.person.avatar, 'dufu');
    assert.equal(st.images.dufu.imagined, true);
    const qa = readFileSync(path.join(dir, 'out', 'qa.md'), 'utf8');
    assert.match(qa, /### 字压在亮物体或图片上（0）/, r.out);
    assert.match(qa, /### 安全区（0）/);
  } finally { rm(path.dirname(dir)); }
});
