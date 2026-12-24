// 3D 镜头（three 幕）：无头浏览器开软件模拟显卡渲染；动点（月亮绕地球）、轨道画得出来；整幕几乎全黑时质检报出来
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { run, T, rm, mathFilm, storyData } from './helpers.mjs';

test('3D 镜头能渲染（月亮绕地球的动点、轨道）；镜头对着空处、整幕全黑时，质检报“3D 画面几乎全黑”', { timeout: 300000 }, () => {
  const moon = { type: 'three', note: '示意图，未按比例', sky: 'space', ground: false, lines: ['月亮绕着地球转', '朝太阳那面总是亮的'], move: { lines: [1, 2], ease: 'linear' },
    sun: { elev: 0, az: 90 }, points: { E: [0, 0, 0], M: ['10*cos(2*pi*u)', 0, '10*sin(2*pi*u)'] },
    camera: [{ pos: [0, 12, 24], look: [0, 0, 0], fov: 50 }],
    objects: [{ sphere: 'E', r: 3, color: '#4FA3E8', label: '地球' }, { orbit: { center: 'E', normal: [0, 1, 0], r: 10 } }, { sphere: 'M', r: 1, color: '#D8D8D8', label: '月亮' }] };
  const dark = { type: 'three', note: '示意图', sky: { top: '#000000', hor: '#000000' }, ground: false, lines: ['这里什么也看不到'],
    camera: [{ pos: [0, 0, 0], look: [0, 0, -10] }], objects: [{ sphere: [0, 0, 50], r: 1 }] };
  const dir = mathFilm([moon, dark], { facts: '| 10、3、1、12、24、2 | 示意用 | — |\n' });
  try {
    const r = run([T('make.mjs'), dir, 'check', 'qa', 'contact']);
    const md = readFileSync(path.join(dir, 'out', 'qa.md'), 'utf8');
    assert.doesNotMatch(r.out + md, /3D 画面建不起来|Error creating WebGL|页面脚本错误/, r.out.slice(-1500));
    const S = storyData(dir), sc = S.scenes.filter(s => s.three);
    assert.equal(sc.length, 2);
    const m = md.match(/(\d+\.\d+)–(\d+\.\d+)s[^\n]*3D 画面几乎全黑/);
    assert.ok(m, `应该报全黑：\n${md}`);
    assert.ok(+m[1] >= sc[1].t0 - 0.5, `只有第二幕（对着空处）该报：${m[0]}`);   // 月亮那一幕不报
    assert.ok(sc[0].three.pts.M.path.length === 121, '动点按 u 取 121 个位置');
  } finally { rm(dir); }
});

test('浅色主题（米色纸本）里的 3D 镜头：标注、示意图说明、前提都用浅色字加深色描边，质检按描边颜色算对比度，不报', { timeout: 300000 }, () => {
  const sc = { type: 'three', note: '示意图，未按比例', sky: 'dusk', lines: ['你站在雨后的草地上', '背后是太阳'],
    camera: [{ pos: [6, 4, 12], look: [0, 2, -10] }], objects: [{ person: '你', at: [0, 0, 0], label: '你' }, { mark: { from: '你', dir: 'antisun', len: 6 }, label: '影子' }] };
  const dir = mathFilm([sc], { assume: ['示意图，没按比例'], extra: { theme: 'paper' }, facts: '| 6、4、12、2、10 | 示意用的坐标 | — |\n' });
  try {
    const r = run([T('make.mjs'), dir, 'check', 'qa']);
    const md = readFileSync(path.join(dir, 'out', 'qa.md'), 'utf8');
    assert.doesNotMatch(r.out + md, /3D 画面建不起来|页面脚本错误/, r.out.slice(-1500));
    assert.equal(JSON.parse(readFileSync(path.join(dir, 'out', 'qa.json'), 'utf8')).counts.contrast, 0, md);
  } finally { rm(dir); }
});
