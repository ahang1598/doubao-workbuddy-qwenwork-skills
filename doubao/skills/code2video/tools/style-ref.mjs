// 参考图 → 配色：用户给一张参考图、要“照这个风格做”时用。从图里取主色，推出底色、正文、次要字、强调色和一个基底主题，
// 写进 $F/style.json，并出一张“参考图 + 色板”的对照图 out/style_ref.jpg；出片前用 compare 拿成片截图和参考图比配色。
//   node style-ref.mjs <片子目录> <参考图>        取色 → style.json、out/style_ref.jpg（参考图拷到 assets/style/）
//   node style-ref.mjs <片子目录> compare         out/stills/ 里的截图和参考图比 → out/style_compare.jpg，打印配色差（ΔE）
// 代码画面能学到的是配色、明暗、留白多少、颜色多少；笔触、纹理学不来——图上的画风要靠 scene.js 里的画法（线粗、平涂还是渐变、描边颜色）
// 去贴，或者在豆包工作里用生图把参考图当风格参考出插图。取色只在本机浏览器里算，不联网。
import { existsSync, mkdirSync, copyFileSync, writeFileSync, readFileSync, readdirSync, rmSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { launch } from './cdp.mjs';

const [Farg, what] = process.argv.slice(2);
if (!Farg || !what) { console.error('用法：node style-ref.mjs <片子目录> <参考图>   或   node style-ref.mjs <片子目录> compare'); process.exit(2); }
const F = path.resolve(Farg);

// 在页面里跑：读图 → 缩到最长边 240 → Lab 空间 k-means（8 类，k-means++ 固定种子）→ 每类的颜色、占比、亮度、彩度
function PAGE_ANALYZE(srcs) {
  const lab = (r, g, b) => {
    const f = v => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
    const R = f(r), G = f(g), B = f(b);
    const X = (0.4124 * R + 0.3576 * G + 0.1805 * B) / 0.9505, Y = 0.2126 * R + 0.7152 * G + 0.0722 * B, Z = (0.0193 * R + 0.1192 * G + 0.9505 * B) / 1.089;
    const h = v => v > 0.008856 ? Math.cbrt(v) : 7.787 * v + 16 / 116;
    return [116 * h(Y) - 16, 500 * (h(X) - h(Y)), 200 * (h(Y) - h(Z))];
  };
  return Promise.all(srcs.map(src => new Promise(res => { const im = new Image(); im.onload = () => res(im); im.onerror = () => res(null); im.src = src; }))).then(ims => {
    const px = [], rgb = [];
    let edges = 0, cnt = 0, colorSum = [0, 0, 0, 0];
    for (const im of ims) {
      if (!im) continue;
      const k = 240 / Math.max(im.naturalWidth, im.naturalHeight), w = Math.max(1, Math.round(im.naturalWidth * k)), h = Math.max(1, Math.round(im.naturalHeight * k));
      const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0, w, h);
      const d = g.getImageData(0, 0, w, h).data, L = new Float32Array(w * h);
      for (let i = 0; i < w * h; i++) {
        const r = d[i * 4], gg = d[i * 4 + 1], b = d[i * 4 + 2]; px.push(lab(r, gg, b)); rgb.push([r, gg, b]); L[i] = 0.2126 * r + 0.7152 * gg + 0.0722 * b;
        const rg = r - gg, yb = 0.5 * (r + gg) - b; colorSum[0] += rg; colorSum[1] += rg * rg; colorSum[2] += yb; colorSum[3] += yb * yb;
      }
      for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) { const i = y * w + x; if (Math.hypot(L[i + 1] - L[i - 1], L[i + w] - L[i - w]) > 40) edges++; cnt++; }
    }
    const n = px.length, K = 8;
    let s = 12345; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
    const C = [px[Math.floor(rnd() * n)]];
    const d2 = (a, b) => (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2;
    while (C.length < K) { const D = px.map(p => Math.min(...C.map(c => d2(p, c)))), tot = D.reduce((a, b) => a + b, 0); let r = rnd() * tot, i = 0; while (r > D[i] && i < n - 1) { r -= D[i]; i++; } C.push(px[i]); }
    const lbl = new Int32Array(n);
    for (let it = 0; it < 20; it++) {
      for (let i = 0; i < n; i++) { let bi = 0, bd = 1e18; for (let k = 0; k < K; k++) { const v = d2(px[i], C[k]); if (v < bd) { bd = v; bi = k; } } lbl[i] = bi; }
      for (let k = 0; k < K; k++) { let a = [0, 0, 0], m = 0; for (let i = 0; i < n; i++) if (lbl[i] === k) { a[0] += px[i][0]; a[1] += px[i][1]; a[2] += px[i][2]; m++; } if (m) C[k] = a.map(v => v / m); }
    }
    const cl = C.map((c, k) => { let a = [0, 0, 0], m = 0; for (let i = 0; i < n; i++) if (lbl[i] === k) { a[0] += rgb[i][0]; a[1] += rgb[i][1]; a[2] += rgb[i][2]; m++; } const v = m ? a.map(x => Math.round(x / m)) : [0, 0, 0]; return { hex: '#' + v.map(x => x.toString(16).padStart(2, '0')).join(''), share: m / n, L: c[0], a: c[1], b: c[2], C: Math.hypot(c[1], c[2]) }; }).filter(c => c.share > 0).sort((p, q) => q.share - p.share);
    const mrg = colorSum[0] / n, myb = colorSum[2] / n;
    const colorful = Math.sqrt(Math.max(0, colorSum[1] / n - mrg * mrg) + Math.max(0, colorSum[3] / n - myb * myb)) + 0.3 * Math.hypot(mrg, myb);
    return { clusters: cl, colorful, edges: cnt ? edges / cnt : 0 };
  });
}
// 在页面里画对照图：左边参考图（或截图拼成的格子），下面一排色块写上 #RRGGBB 和用途
function PAGE_SHEET(left, right, rows) {
  const W = 1600, H = 900, c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d');
  g.fillStyle = '#f4f1ea'; g.fillRect(0, 0, W, H);
  const load = src => new Promise(res => { const im = new Image(); im.onload = () => res(im); im.onerror = () => res(null); im.src = src; });
  const fit = (im, x, y, w, h) => { if (!im) return; const k = Math.min(w / im.naturalWidth, h / im.naturalHeight), iw = im.naturalWidth * k, ih = im.naturalHeight * k; g.drawImage(im, x + (w - iw) / 2, y + (h - ih) / 2, iw, ih); };
  return Promise.all([Promise.all(left.map(load)), Promise.all(right.map(load))]).then(([L, R]) => {
    g.font = '600 26px "PingFang SC","Noto Sans CJK SC",sans-serif'; g.fillStyle = '#333'; g.textBaseline = 'top';
    g.fillText(right.length ? '参考图' : '参考图', 30, 20);
    fit(L[0], 30, 60, right.length ? 760 : 1540, 560);
    if (right.length) {
      g.fillText('成片截图', 820, 20);
      const cols = 2, cw = 375, ch = 270;
      R.slice(0, 4).forEach((im, i) => fit(im, 820 + (i % cols) * (cw + 10), 60 + Math.floor(i / cols) * (ch + 20), cw, ch));
    }
    rows.forEach(([label, sw], r) => {
      const y = 650 + r * 120; g.fillStyle = '#333'; g.fillText(label, 30, y + 34);
      sw.forEach(([hex, name], i) => {
        const x = 230 + i * 170; g.fillStyle = hex; g.fillRect(x, y, 150, 70); g.strokeStyle = 'rgba(0,0,0,0.25)'; g.strokeRect(x, y, 150, 70);
        g.fillStyle = '#333'; g.font = '500 20px "PingFang SC","Noto Sans CJK SC",sans-serif'; g.fillText(`${name} ${hex}`, x, y + 78); g.font = '600 26px "PingFang SC","Noto Sans CJK SC",sans-serif';
      });
    });
    return c.toDataURL('image/jpeg', 0.9);
  });
}

// 颜色工具（Node 这边）
const hexRgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const rgbHex = v => '#' + v.map(x => Math.max(0, Math.min(255, Math.round(x))).toString(16).padStart(2, '0')).join('');
const relLum = h => { const [r, g, b] = hexRgb(h).map(v => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
const contrast = (a, b) => { const x = relLum(a), y = relLum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
const mixHex = (a, b, u) => rgbHex(hexRgb(a).map((v, i) => v + (hexRgb(b)[i] - v) * u));
// Lab ↔ hex：只调明度、保留色相和彩度时用
const hexLab = h => {
  const [R, G, B] = hexRgb(h).map(v => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
  const f = v => v > 0.008856 ? Math.cbrt(v) : 7.787 * v + 16 / 116, X = f((0.4124 * R + 0.3576 * G + 0.1805 * B) / 0.9505), Y = f(0.2126 * R + 0.7152 * G + 0.0722 * B), Z = f((0.0193 * R + 0.1192 * G + 0.9505 * B) / 1.089);
  return [116 * Y - 16, 500 * (X - Y), 200 * (Y - Z)];
};
const labHex = ([L, a, b]) => {
  const fy = (L + 16) / 116, fx = fy + a / 500, fz = fy - b / 200, inv = t => t ** 3 > 0.008856 ? t ** 3 : (t - 16 / 116) / 7.787;
  const X = inv(fx) * 0.9505, Y = inv(fy), Z = inv(fz) * 1.089, gam = v => { v = Math.max(0, Math.min(1, v)); return v <= 0.0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - 0.055; };
  return rgbHex([3.2406 * X - 1.5372 * Y - 0.4986 * Z, -0.9689 * X + 1.8758 * Y + 0.0415 * Z, 0.0557 * X - 0.204 * Y + 1.057 * Z].map(v => gam(v) * 255));
};
const withL = (h, L) => { const [, a, b] = hexLab(h); return labHex([L, a, b]); };
// 只调明度（浅底往暗调、暗底往亮调），直到和底色的对比度够；色相和彩度尽量保留
function ensure(fg, bg, need) { const light = hexLab(bg)[0] > 50, [L0] = hexLab(fg); let c = fg; for (let k = 1; k <= 50 && contrast(c, bg) < need; k++) c = withL(fg, light ? L0 - k * 2 : L0 + k * 2); return c; }
const hueDist = (p, q) => { let d = Math.abs(Math.atan2(p.b, p.a) - Math.atan2(q.b, q.a)) * 180 / Math.PI; return d > 180 ? 360 - d : d; };

async function inPage(fn, args) {
  const html = path.join(F, '.style-ref.html');
  writeFileSync(html, '<!doctype html><meta charset="utf-8"><body></body>');
  const browser = await launch({});
  try {
    const page = await browser.open(pathToFileURL(html).href);
    return await page.run(`(${fn.toString()})(...${JSON.stringify(args)})`);
  } finally { await browser.close(); rmSync(html, { force: true }); }
}
const save = (dataUrl, file) => { mkdirSync(path.dirname(file), { recursive: true }); writeFileSync(file, Buffer.from(dataUrl.slice(dataUrl.indexOf(',') + 1), 'base64')); };

if (what !== 'compare') {
  // ── 取色
  const src = path.resolve(what);
  if (!existsSync(src)) { console.error('没有这张图：' + src); process.exit(2); }
  const ext = path.extname(src).toLowerCase() || '.jpg', rel = `assets/style/ref${ext}`;
  mkdirSync(path.join(F, 'assets/style'), { recursive: true });
  copyFileSync(src, path.join(F, rel));
  const r = await inPage(PAGE_ANALYZE, [[rel]]);
  const cl = r.clusters, bg0 = cl[0], dark = bg0.L < 50;
  // 底色：参考图占比最大的颜色，色相不变，明度拉到能放字的范围（浅底 ≥86、暗底 ≤16；老画的纸色发暗，直接用字放不上去）
  const bg = { ...bg0, hex: withL(bg0.hex, dark ? Math.min(bg0.L, 16) : Math.max(bg0.L, 86)) };
  // 正文：浅底取图里最深的颜色、暗底取最亮的（占比 ≥2%），只调明度推到 7:1；次要字：正文和底色之间，≥4.5:1
  const big = cl.filter(c => c.share >= 0.02 && c !== bg0);
  // 正文要素净：彩度高的颜色扣分（留给强调色），选中的再把彩度压到 18 以内
  const inkC = big.sort((p, q) => (Math.abs(q.L - bg0.L) - 0.6 * q.C) - (Math.abs(p.L - bg0.L) - 0.6 * p.C))[0] || { hex: dark ? '#F3EEE4' : '#23262F' };
  const desat = (h, maxC) => { const [L, a, b] = hexLab(h), C = Math.hypot(a, b), k = C > maxC ? maxC / C : 1; return labHex([L, a * k, b * k]); };
  const ink = ensure(desat(inkC.hex, 18), bg.hex, 7);
  // 强调色：彩度 ≥25、占比 ≥0.3% 的颜色里，和底色色相差得远、又鲜艳的那个；只调明度推到 3:1。图里没有鲜艳色就用基底主题自己的
  const acc = cl.filter(c => c !== bg0 && c.hex !== inkC.hex && c.share >= 0.003 && c.C >= 25).sort((p, q) => q.C * (0.5 + hueDist(q, bg0) / 180) * Math.sqrt(q.share) - p.C * (0.5 + hueDist(p, bg0) / 180) * Math.sqrt(p.share))[0];
  const theme = dark ? 'cinema' : (bg0.b > 12 && bg0.C > 10 ? 'ink' : 'paper');
  const vivid = h => { const [L, a, b] = hexLab(h), C = Math.hypot(a, b), k = Math.min(1.3, 90 / Math.max(1, C)); return labHex([L, a * k, b * k]); };   // 聚类平均会把颜色拉灰，强调色提一点彩度
  const accent = acc ? ensure(vivid(acc.hex), bg.hex, 3) : { cinema: '#E9C47C', ink: '#9C2A22', paper: '#B83D28' }[theme];
  const dim = ensure(mixHex(ink, bg.hex, 0.45), bg.hex, 4.5);
  const main = cl.filter(c => c.share >= 0.05).length;
  const out = { from: rel, theme, palette: { bg: bg.hex, ink, dim, accent, from: rel },
    stats: { dark, bg_share: +bg0.share.toFixed(2), main_colors: main, colorful: Math.round(r.colorful), edges: +r.edges.toFixed(3), accent_found: !!acc },
    clusters: cl.map(c => ({ hex: c.hex, share: +c.share.toFixed(3), L: Math.round(c.L), C: Math.round(c.C) })) };
  writeFileSync(path.join(F, 'style.json'), JSON.stringify(out, null, 1));
  const img = await inPage(PAGE_SHEET, [[rel], [], [['参考图主色', cl.slice(0, 8).map(c => [c.hex, `${Math.round(c.share * 100)}%`])], ['取出的配色', [[bg.hex, '底色'], [ink, '正文'], [dim, '次要字'], [accent, '强调色']]]]]);
  save(img, path.join(F, 'out/style_ref.jpg'));
  const tips = [
    `明暗：${dark ? '暗底' : '浅底'}（底色占 ${Math.round(bg0.share * 100)}%${bg0.share > 0.45 ? '，留白多：画面元素少而大' : bg0.share < 0.2 ? '，画面铺得满' : ''}；原图底色 ${bg0.hex}，为了放得下字调成 ${bg.hex}）`,
    `颜色：主色 ${main} 个，色彩度 ${Math.round(r.colorful)}（${r.colorful > 45 ? '很鲜艳' : r.colorful > 20 ? '中等' : '素净'}）${acc ? '' : '；图里没有鲜艳的强调色，用了基底主题的'}`,
    `线条：边缘密度 ${(r.edges * 100).toFixed(1)}%（${r.edges > 0.12 ? '线多、细节密：适合线描、描边' : r.edges < 0.04 ? '色块为主：平涂、少描边' : '线和色块都有'}）`,
  ];
  console.log(`取色好了 → style.json、out/style_ref.jpg（参考图拷到 ${rel}）\n` +
    `film.json 里写：\n  "theme": "${theme}",\n  "palette": ${JSON.stringify(out.palette)}\n` + tips.map(t => '- ' + t).join('\n') +
    '\n下一步：Read 参考图和 out/style_ref.jpg，把画风（线粗、平涂还是渐变、描边、构图、留白）写进 style.md，scene.js 照着画；出 stills 后跑 compare');
} else {
  // ── 成片截图和参考图比配色
  const st = existsSync(path.join(F, 'style.json')) ? JSON.parse(readFileSync(path.join(F, 'style.json'), 'utf8')) : null;
  if (!st) { console.error('先跑：node style-ref.mjs <片子目录> <参考图>'); process.exit(2); }
  const sd = path.join(F, 'out/stills'), stills = existsSync(sd) ? readdirSync(sd).filter(f => /\.jpe?g$/i.test(f)).sort().map(f => `out/stills/${f}`) : [];
  if (!stills.length) { console.error('out/stills/ 里没有截图：先跑 make.mjs F stills 几个时刻'); process.exit(2); }
  const ref = await inPage(PAGE_ANALYZE, [[st.from]]), got = await inPage(PAGE_ANALYZE, [stills]);
  const de = (p, q) => Math.hypot(p.L - q.L, p.a - q.a, p.b - q.b);
  // 底色单独比（取色时为了放得下字调过亮度，差 20 左右正常）；其余占比 ≥3% 的颜色，在截图里去掉底色后找最近的，按占比加权平均
  const gotBg = got.clusters[0], refBg = ref.clusters[0], dBg = de(gotBg, refBg);
  const mains = ref.clusters.slice(1).filter(c => c.share >= 0.03), rest = got.clusters.slice(1), wsum = mains.reduce((a, c) => a + c.share, 0);
  const dE = mains.length && rest.length ? mains.reduce((a, c) => a + c.share * Math.min(...rest.map(g => de(c, g))), 0) / Math.max(1e-6, wsum) : 0;
  const dL = gotBg.L - refBg.L, dCol = got.colorful - ref.colorful;
  const img = await inPage(PAGE_SHEET, [[st.from], stills.slice(0, 4), [['参考图主色', ref.clusters.slice(0, 8).map(c => [c.hex, `${Math.round(c.share * 100)}%`])], ['截图主色', got.clusters.slice(0, 8).map(c => [c.hex, `${Math.round(c.share * 100)}%`])]]]);
  save(img, path.join(F, 'out/style_compare.jpg'));
  const verdict = dE < 12 ? '很接近' : dE < 20 ? '大体接近' : '差得多';
  console.log(`主色差 ΔE ${dE.toFixed(1)}（底色以外的颜色，${verdict}；<12 很接近，<20 大体接近）；底色差 ΔE ${dBg.toFixed(1)}（亮度 ${dL > 0 ? '+' : ''}${dL.toFixed(0)}，为放字调过亮度，20 左右正常）；色彩度 截图 ${Math.round(got.colorful)} / 参考图 ${Math.round(ref.colorful)}\n` +
    `对照图 → out/style_compare.jpg（Read 看：构图、留白、线条像不像，数字只管颜色）`);
  writeFileSync(path.join(F, 'out/style_compare.json'), JSON.stringify({ dE: +dE.toFixed(1), dBg: +dBg.toFixed(1), dL: Math.round(dL), colorful: [Math.round(got.colorful), Math.round(ref.colorful)], verdict }, null, 1));
}
