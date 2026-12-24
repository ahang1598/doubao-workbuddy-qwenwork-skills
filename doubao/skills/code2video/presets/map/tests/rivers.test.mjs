// 片子自己的河道（10-23：官渡要按东汉黄河画，乌巢、阳武在河南岸；淝水这条小河随包数据里没有）：
// 片子目录写 rivers.json，map 那一步把随包的河在截断经度以东换成当时的走向，或者新加一条河
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { applyCustomRivers, densify } from '../tools/map/custom_rivers.mjs';

const R0 = () => ({ lines: [
  { name: 'Huang', parts: [[[110.7, 37.4], [110.5, 36.0], [110.3, 34.6]]] },                                  // 晋陕之间南北向的一段，不跨截断处
  { name: 'Huang', parts: [[[110.3, 34.6], [112.0, 34.9], [113.5, 34.98], [114.0, 34.92], [116.0, 35.6]]] },   // 东西向的一段，跨过 113.55
  { name: 'Huai', parts: [[[114.0, 32.4], [117.0, 32.9]]] }] });

test('rivers.json：随包的河在截断经度以东换成古河道，同名不跨截断处的那段不动；新加的小河用中文名', () => {
  const R = R0();
  const names = applyCustomRivers(R, { rivers: [
    { name: '东汉黄河', replace: { name: 'Huang', east: 113.55 }, points: [[113.75, 35.03], [114.15, 35.23], [114.53, 35.62]] },
    { name: '淝水', points: [[116.95, 32.32], [116.81, 32.59], [116.79, 32.66]] }] });
  assert.deepEqual(names, ['东汉黄河', '淝水']);
  const [ns, ew] = R.lines.filter(x => x.name === 'Huang');
  assert.deepEqual(ns.parts, [[[110.7, 37.4], [110.5, 36.0], [110.3, 34.6]]], '南北向那段不动');
  const p = ew.parts[0];
  assert.ok(p.slice(0, 3).every(q => q[0] <= 113.55), '截断处以西的今河道留着');
  assert.ok(!p.some(q => q[0] > 113.55 && q[1] < 35.0), '截断处以东的今河道（北纬 35 度以南）去掉了');
  assert.deepEqual(p[p.length - 1], [114.53, 35.62], '接上了古河道，一直到最后一个点');
  const fei = R.lines.find(x => x.name === '淝水');
  assert.ok(fei && fei.parts[0].length > 3, '新加的河，点加密过');
});

test('rivers.json：写错了报清楚', () => {
  assert.throws(() => applyCustomRivers(R0(), { rivers: [{ name: '淝水', points: [[116.9, 32.3]] }] }), /至少两个点/);
  assert.throws(() => applyCustomRivers(R0(), { rivers: [{ name: 'x', replace: { name: 'Huang' }, points: [[1, 1], [2, 2]] }] }), /east.*west/);
  assert.throws(() => applyCustomRivers(R0(), { rivers: [{ name: 'x', replace: { name: 'Yangtze', east: 113 }, points: [[1, 1], [2, 2]] }] }), /不在这片地图里/);
  assert.equal(densify([[0, 0], [0.3, 0]]).length, 11, '0.3 度加密成 10 段');
});
