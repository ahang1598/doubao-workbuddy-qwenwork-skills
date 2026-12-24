// 程序化材质贴图：全部用 Canvas 现画，保证离线、可复现、无外部依赖
import * as THREE from 'three';

const CJK = '"Noto Serif CJK SC", "Noto Sans CJK SC", serif';

function makeCanvas(w, h) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  return c;
}
function toTex(c, { repeatX = 1, repeatY = 1, srgb = true, aniso = 8 } = {}) {
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(repeatX, repeatY);
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.anisotropy = aniso;
  t.needsUpdate = true;
  return t;
}
function noise(ctx, w, h, amount = 0.06, seed = 1) {
  let s = seed;
  const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const img = ctx.getImageData(0, 0, w, h);
  const d = img.data;
  for (let i = 0; i < d.length; i += 4) {
    const n = (rnd() - 0.5) * 255 * amount;
    d[i] += n; d[i + 1] += n; d[i + 2] += n;
  }
  ctx.putImageData(img, 0, 0);
}

// ---------- 汉白玉 ----------
export function marbleTexture() {
  const w = 1024, h = 1024, c = makeCanvas(w, h), x = c.getContext('2d');
  const g = x.createLinearGradient(0, 0, w, h);
  g.addColorStop(0, '#eeebe1');
  g.addColorStop(0.5, '#e2ded2');
  g.addColorStop(1, '#ece9df');
  x.fillStyle = g; x.fillRect(0, 0, w, h);
  // 淡灰纹理
  let s = 7;
  const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 26; i++) {
    x.beginPath();
    x.strokeStyle = `rgba(150,148,138,${0.10 + rnd() * 0.12})`;
    x.lineWidth = 0.6 + rnd() * 2.2;
    let px = rnd() * w, py = rnd() * h;
    x.moveTo(px, py);
    for (let k = 0; k < 12; k++) {
      px += (rnd() - 0.35) * 90; py += (rnd() - 0.5) * 60;
      x.lineTo(px, py);
    }
    x.stroke();
  }
  // 微弱斑点
  for (let i = 0; i < 900; i++) {
    x.fillStyle = `rgba(${180 + rnd() * 50},${178 + rnd() * 50},${168 + rnd() * 50},${rnd() * 0.25})`;
    x.beginPath(); x.arc(rnd() * w, rnd() * h, rnd() * 2.2, 0, 6.283); x.fill();
  }
  return toTex(c, { repeatX: 3, repeatY: 3, aniso: 8 });
}

// ---------- 金砖地面 ----------
export function floorTexture() {
  const w = 1024, h = 1024, c = makeCanvas(w, h), x = c.getContext('2d');
  x.fillStyle = '#6e6659'; x.fillRect(0, 0, w, h);
  const n = 8, sz = w / n;
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
    const v = 96 + ((i * 7 + j * 13) % 5) * 5;
    x.fillStyle = `rgb(${v + 12},${v + 8},${v})`;
    x.fillRect(i * sz + 1.5, j * sz + 1.5, sz - 3, sz - 3);
    x.fillStyle = 'rgba(255,240,215,0.06)';
    x.fillRect(i * sz + 1.5, j * sz + 1.5, sz - 3, 2);
  }
  x.strokeStyle = 'rgba(30,26,22,0.55)'; x.lineWidth = 2;
  for (let i = 0; i <= n; i++) {
    x.beginPath(); x.moveTo(i * sz, 0); x.lineTo(i * sz, h); x.stroke();
    x.beginPath(); x.moveTo(0, i * sz); x.lineTo(w, i * sz); x.stroke();
  }
  noise(x, w, h, 0.05, 3);
  return toTex(c, { repeatX: 2, repeatY: 2 });
}

// ---------- 蓝琉璃瓦 ----------
// LatheGeometry 的 u 沿圆周展开，故画竖直条纹即形成径向瓦垄
export function tileTexture() {
  const w = 1024, h = 1024, c = makeCanvas(w, h), x = c.getContext('2d');
  const g = x.createLinearGradient(0, 0, 0, h);
  g.addColorStop(0, '#12335f');       // 近檐口略深
  g.addColorStop(0.55, '#1d4a80');
  g.addColorStop(1, '#173c6b');
  x.fillStyle = g; x.fillRect(0, 0, w, h);

  const ribs = 46, rw = w / ribs;
  for (let i = 0; i < ribs; i++) {
    const px = i * rw;
    // 板瓦凹槽
    const gg = x.createLinearGradient(px, 0, px + rw, 0);
    gg.addColorStop(0, 'rgba(3,12,26,0.92)');
    gg.addColorStop(0.18, 'rgba(20,48,86,0.9)');
    gg.addColorStop(0.5, 'rgba(34,78,138,1)');
    gg.addColorStop(0.78, 'rgba(30,70,124,1)');
    gg.addColorStop(1, 'rgba(8,24,46,0.8)');
    x.fillStyle = gg; x.fillRect(px, 0, rw, h);
    // 筒瓦脊线（中央凸起高光）
    const hl = x.createLinearGradient(px + rw * 0.30, 0, px + rw * 0.70, 0);
    hl.addColorStop(0, 'rgba(150,192,240,0)');
    hl.addColorStop(0.42, 'rgba(168,205,246,0.55)');
    hl.addColorStop(0.5, 'rgba(120,164,214,0.55)');
    hl.addColorStop(0.58, 'rgba(150,190,238,0.5)');
    hl.addColorStop(1, 'rgba(120,165,220,0)');
    x.fillStyle = hl; x.fillRect(px, 0, rw, h);
  }
  // 横向瓦垄分段（每垄一块瓦）
  for (let y = 0; y < h; y += 32) {
    x.fillStyle = 'rgba(2,10,22,0.55)';
    x.fillRect(0, y, w, 2.6);
    x.fillStyle = 'rgba(150,190,236,0.20)';
    x.fillRect(0, y + 3, w, 1.6);
  }
  // 琉璃釉斑
  let s = 11;
  const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 340; i++) {
    x.fillStyle = `rgba(${120 + rnd() * 90},${170 + rnd() * 70},${230 + rnd() * 25},${0.03 + rnd() * 0.09})`;
    x.beginPath(); x.ellipse(rnd() * w, rnd() * h, 4 + rnd() * 22, 2 + rnd() * 8, rnd() * 3, 0, 6.283); x.fill();
  }
  return toTex(c, { repeatX: 3, repeatY: 2.4, aniso: 16 });
}

// ---------- 檐口瓦当/滴水 ----------
export function eaveRimTexture() {
  const w = 1024, h = 128, c = makeCanvas(w, h), x = c.getContext('2d');
  x.fillStyle = '#0d2746'; x.fillRect(0, 0, w, h);
  const n = 64, step = w / n;
  for (let i = 0; i < n; i++) {
    const px = i * step + step / 2;
    // 瓦当圆头
    const rg = x.createRadialGradient(px, h * 0.42, 1, px, h * 0.42, step * 0.44);
    rg.addColorStop(0, '#3c6ea8');
    rg.addColorStop(0.55, '#1e4c80');
    rg.addColorStop(1, '#0e2b4c');
    x.fillStyle = rg;
    x.beginPath(); x.arc(px, h * 0.42, step * 0.44, 0, 6.283); x.fill();
    x.strokeStyle = 'rgba(198,222,248,0.55)'; x.lineWidth = 1.2;
    x.beginPath(); x.arc(px, h * 0.42, step * 0.30, 0, 6.283); x.stroke();
    // 滴水尖
    x.fillStyle = '#123a63';
    x.beginPath();
    x.moveTo(px + step * 0.46, h * 0.18);
    x.lineTo(px + step * 0.46, h * 0.95);
    x.lineTo(px + step * 0.02, h * 0.72);
    x.closePath(); x.fill();
  }
  x.fillStyle = 'rgba(0,0,0,0.35)'; x.fillRect(0, 0, w, 6);
  return toTex(c, { repeatX: 2, repeatY: 1, aniso: 16 });
}

// ---------- 和玺彩画（梁枋） ----------
export function caihuaTexture() {
  const w = 2048, h = 256, c = makeCanvas(w, h), x = c.getContext('2d');
  const BLUE = '#123a63', GREEN = '#14603f', GOLD = '#e3c05c', DEEP = '#0a2540';
  x.fillStyle = BLUE; x.fillRect(0, 0, w, h);

  // 两端箍头（绿地金线）
  for (const [x0, wid] of [[0, w * 0.09], [w * 0.91, w * 0.09]]) {
    x.fillStyle = GREEN; x.fillRect(x0, 0, wid, h);
    x.strokeStyle = GOLD; x.lineWidth = 5;
    x.strokeRect(x0 + 8, 8, wid - 16, h - 16);
    x.strokeStyle = 'rgba(227,192,92,0.55)'; x.lineWidth = 2;
    x.strokeRect(x0 + 18, 18, wid - 36, h - 36);
  }
  // 藻头（绿地卷云）
  for (const x0 of [w * 0.09, w * 0.78]) {
    x.fillStyle = GREEN; x.fillRect(x0, 0, w * 0.13, h);
    drawCloud(x, x0 + w * 0.065, h * 0.42, 34, GOLD, 0.9);
    drawCloud(x, x0 + w * 0.065, h * 0.72, 24, GOLD, 0.7);
  }
  // 枋心（青地团龙）
  const fx = w * 0.22, fw = w * 0.56;
  x.fillStyle = DEEP; x.fillRect(fx, h * 0.09, fw, h * 0.82);
  x.strokeStyle = GOLD; x.lineWidth = 6;
  x.strokeRect(fx, h * 0.09, fw, h * 0.82);
  x.strokeStyle = 'rgba(227,192,92,0.7)'; x.lineWidth = 2.5;
  x.strokeRect(fx + 12, h * 0.09 + 12, fw - 24, h * 0.82 - 24);

  // 团龙：居中的盘龙（宽高比接近 1，不会被拉扁）
  drawCoilDragon(x, fx + fw * 0.27, h * 0.5, 62, GOLD);
  drawCoilDragon(x, fx + fw * 0.5, h * 0.5, 98, GOLD);
  drawCoilDragon(x, fx + fw * 0.73, h * 0.5, 62, GOLD);
  // 两侧云纹
  drawCloud(x, fx + fw * 0.14, h * 0.34, 26, GOLD, 0.85);
  drawCloud(x, fx + fw * 0.14, h * 0.66, 22, GOLD, 0.75);
  drawCloud(x, fx + fw * 0.86, h * 0.34, 26, GOLD, 0.85);
  drawCloud(x, fx + fw * 0.86, h * 0.66, 22, GOLD, 0.75);

  // 枋心内上下金线
  x.fillStyle = GOLD;
  x.fillRect(fx, h * 0.09, fw, 3);
  x.fillRect(fx, h * 0.91 - 3, fw, 3);
  return toTex(c, { repeatX: 1, repeatY: 1, aniso: 8, wrapS: true });
}

// 卷云纹
function drawCloud(x, cx, cy, r, gold, alpha = 1) {
  x.save();
  x.globalAlpha = alpha;
  x.strokeStyle = gold;
  x.lineWidth = Math.max(1.2, r * 0.14);
  x.lineCap = 'round';
  for (let k = 0; k < 3; k++) {
    const rr = r * (0.32 + k * 0.22);
    const a0 = -0.6 + k * 0.5;
    x.beginPath();
    x.arc(cx + r * (k - 1) * 0.55, cy, rr, a0, a0 + Math.PI * 1.25);
    x.stroke();
  }
  x.beginPath();
  x.moveTo(cx - r * 0.95, cy + r * 0.55);
  x.lineTo(cx + r * 0.95, cy + r * 0.55);
  x.stroke();
  x.restore();
}

// 团龙：螺旋盘绕的龙身 + 龙首 + 四爪 + 火焰尾
function drawCoilDragon(x, cx, cy, R, gold) {
  x.save();
  x.strokeStyle = gold;
  x.fillStyle = gold;
  x.lineCap = 'round';
  const turns = 1.55;
  const N = 96;
  for (let i = 0; i < N; i++) {
    const t0 = i / N, t1 = (i + 1) / N;
    const a0 = t0 * Math.PI * 2 * turns - 0.6, a1 = t1 * Math.PI * 2 * turns - 0.6;
    const r0 = R * (0.30 + 0.70 * t0), r1 = R * (0.30 + 0.70 * t1);
    const wd = R * (0.15 - 0.10 * t0);
    x.lineWidth = Math.max(1.6, wd);
    x.beginPath();
    x.moveTo(cx + Math.cos(a0) * r0, cy + Math.sin(a0) * r0 * 0.94);
    x.lineTo(cx + Math.cos(a1) * r1, cy + Math.sin(a1) * r1 * 0.94);
    x.stroke();
  }
  // 背鳍
  for (let i = 8; i < N - 10; i += 6) {
    const t = i / N;
    const a = t * Math.PI * 2 * turns - 0.6;
    const r = R * (0.30 + 0.70 * t);
    const px = cx + Math.cos(a) * r, py = cy + Math.sin(a) * r * 0.94;
    const nx = Math.cos(a) * 0.10 * R, ny = Math.sin(a) * 0.10 * R;
    x.lineWidth = Math.max(1, 0.045 * R);
    x.beginPath(); x.moveTo(px, py); x.lineTo(px + nx * 1.5, py + ny * 1.5); x.stroke();
  }
  // 四爪（自中心向外的短肢）
  for (const [ang, dir] of [[0.6, 1], [2.2, -1], [3.7, 1], [5.3, -1]]) {
    const r = R * 0.66;
    const px = cx + Math.cos(ang) * r, py = cy + Math.sin(ang) * r * 0.94;
    x.lineWidth = Math.max(1.6, 0.07 * R);
    x.beginPath();
    x.moveTo(px, py);
    x.quadraticCurveTo(px + Math.cos(ang) * 0.14 * R, py + dir * 0.12 * R,
                       px + Math.cos(ang) * 0.22 * R, py + dir * 0.20 * R);
    x.stroke();
    for (let k = -1; k <= 1; k++) {
      x.lineWidth = Math.max(1, 0.03 * R);
      x.beginPath();
      x.moveTo(px + Math.cos(ang) * 0.22 * R, py + dir * 0.20 * R);
      x.lineTo(px + Math.cos(ang) * 0.28 * R + k * 0.05 * R, py + dir * 0.26 * R);
      x.stroke();
    }
  }
  // 龙首（螺旋外端）
  const aE = Math.PI * 2 * turns - 0.6;
  const hx = cx + Math.cos(aE) * R * 1.0, hy = cy + Math.sin(aE) * R * 1.0 * 0.94;
  x.beginPath(); x.ellipse(hx, hy, 0.16 * R, 0.12 * R, 0, 0, Math.PI * 2); x.fill();
  // 张口与双角
  x.beginPath();
  x.moveTo(hx + 0.10 * R, hy + 0.02 * R);
  x.lineTo(hx + 0.24 * R, hy - 0.03 * R);
  x.lineTo(hx + 0.24 * R, hy + 0.04 * R);
  x.lineTo(hx + 0.10 * R, hy + 0.10 * R);
  x.closePath(); x.fill();
  x.lineWidth = Math.max(1.2, 0.04 * R);
  x.beginPath();
  x.moveTo(hx - 0.02 * R, hy - 0.10 * R); x.lineTo(hx - 0.14 * R, hy - 0.24 * R);
  x.moveTo(hx + 0.02 * R, hy - 0.11 * R); x.lineTo(hx + 0.10 * R, hy - 0.26 * R);
  x.stroke();
  // 火焰珠
  drawPeal(x, cx, cy, 0.22 * R, gold);
  x.restore();
}

function drawPeal(x, cx, cy, r, gold) {
  x.save();
  x.strokeStyle = gold;
  x.lineWidth = 2;
  x.beginPath(); x.arc(cx, cy, r * 0.55, 0, Math.PI * 2); x.fillStyle = gold; x.fill();
  for (let k = 0; k < 8; k++) {
    const a = (k / 8) * Math.PI * 2;
    x.beginPath();
    x.moveTo(cx + Math.cos(a) * r * 0.62, cy + Math.sin(a) * r * 0.62);
    x.lineTo(cx + Math.cos(a) * r * 1.0, cy + Math.sin(a) * r * 1.0);
    x.stroke();
  }
  x.restore();
}

export function doorTexture() {
  const w = 256, h = 1024, c = makeCanvas(w, h), x = c.getContext('2d');
  const RED = '#8f2a20', DARKRED = '#6b1e16', GOLD = '#d8b25a';
  x.fillStyle = RED; x.fillRect(0, 0, w, h);
  // 边梃
  x.fillStyle = DARKRED;
  x.fillRect(0, 0, 14, h); x.fillRect(w - 14, 0, 14, h);
  x.fillRect(0, 0, w, 14); x.fillRect(0, h - 14, w, 14);

  // 格心（三交六椀菱花）
  const gy = 74, gh = 520;
  x.fillStyle = '#5b1a13';
  x.fillRect(22, gy, w - 44, gh);
  x.save();
  x.beginPath(); x.rect(22, gy, w - 44, gh); x.clip();
  x.strokeStyle = GOLD; x.lineWidth = 2.6;
  const cell = 44;
  for (let i = -14; i < 14; i++) {
    x.beginPath(); x.moveTo(22 + i * cell, gy); x.lineTo(22 + i * cell + gh, gy + gh); x.stroke();
    x.beginPath(); x.moveTo(22 + i * cell, gy + gh); x.lineTo(22 + i * cell + gh, gy); x.stroke();
  }
  // 六椀花心
  x.fillStyle = 'rgba(216,178,90,0.9)';
  for (let a = -2; a < 8; a++) for (let b = 0; b < 4; b++) {
    const px = 22 + a * cell * 1.0 + cell / 2, py = gy + cell / 2 + b * cell;
    x.beginPath(); x.arc(px, py, 3.4, 0, 6.283); x.fill();
  }
  x.restore();
  // 格心边框
  x.strokeStyle = GOLD; x.lineWidth = 3;
  x.strokeRect(22, gy, w - 44, gh);

  // 绦环板
  const py2 = gy + gh + 22, ph = 132;
  x.fillStyle = DARKRED; x.fillRect(22, py2, w - 44, ph);
  x.strokeStyle = GOLD; x.lineWidth = 2.4; x.strokeRect(32, py2 + 10, w - 64, ph - 20);
  x.fillStyle = 'rgba(216,178,90,0.55)';
  for (let i = 0; i < 3; i++) x.fillRect(52 + i * 52, py2 + 52, 30, 28);

  // 裙板（贴金云纹）
  const sy = py2 + ph + 22, sh = h - sy - 16;
  x.fillStyle = DARKRED; x.fillRect(22, sy, w - 44, sh);
  x.strokeStyle = GOLD; x.lineWidth = 3; x.strokeRect(32, sy + 12, w - 64, sh - 24);
  x.strokeStyle = 'rgba(216,178,90,0.95)'; x.lineWidth = 3.4;
  x.beginPath(); x.arc(w / 2, sy + sh / 2, 44, 0, 6.283); x.stroke();
  x.beginPath(); x.arc(w / 2, sy + sh / 2, 22, 0, 6.283); x.stroke();
  for (let i = 0; i < 10; i++) {
    const a = i * 0.628;
    x.beginPath();
    x.moveTo(w / 2 + Math.cos(a) * 24, sy + sh / 2 + Math.sin(a) * 24);
    x.lineTo(w / 2 + Math.cos(a) * 42, sy + sh / 2 + Math.sin(a) * 42);
    x.stroke();
  }
  return toTex(c, { repeatX: 1, repeatY: 1, aniso: 8 });
}

// ---------- 龙井柱：沥粉贴金蟠龙 ----------
export function dragonColumnTexture() {
  const w = 1024, h = 1024, c = makeCanvas(w, h), x = c.getContext('2d');
  const g = x.createLinearGradient(0, 0, w, 0);
  g.addColorStop(0, '#6d1e15'); g.addColorStop(0.30, '#a83322');
  g.addColorStop(0.5, '#b23a26'); g.addColorStop(0.72, '#8d2a1d'); g.addColorStop(1, '#5f1a12');
  x.fillStyle = g; x.fillRect(0, 0, w, h);

  // 一尾蟠龙自柱脚盘绕而上（沥粉贴金）
  const GOLD = '#e8c268', HI = '#ffe9ad';
  const spine = [];
  for (let i = 0; i <= 120; i++) {
    const t = i / 120;
    spine.push([w * (0.5 + 0.40 * Math.sin(t * Math.PI * 2.6 - 0.4)),
                h * (0.06 + 0.86 * t), t]);
  }
  x.lineCap = 'round';
  for (let i = 0; i < spine.length - 1; i++) {
    const t = spine[i][2];
    const wd = (0.10 - 0.055 * Math.abs(t - 0.35)) * w;
    x.strokeStyle = GOLD; x.lineWidth = Math.max(4, wd);
    x.beginPath(); x.moveTo(spine[i][0], spine[i][1]); x.lineTo(spine[i + 1][0], spine[i + 1][1]); x.stroke();
    x.strokeStyle = HI; x.lineWidth = Math.max(2, wd * 0.45);
    x.beginPath();
    x.moveTo(spine[i][0] - wd * 0.22, spine[i][1]); x.lineTo(spine[i + 1][0] - wd * 0.22, spine[i + 1][1]);
    x.stroke();
  }
  // 鳞
  x.fillStyle = 'rgba(122,36,24,0.55)';
  for (let i = 6; i < spine.length - 6; i += 3) {
    const p = spine[i];
    x.beginPath(); x.arc(p[0], p[1], 9, 0, Math.PI * 2); x.fill();
  }
  // 四爪
  for (const t of [0.22, 0.42, 0.62, 0.80]) {
    const p = spine[Math.floor(t * 120)];
    const dir = (Math.round(t * 10) % 2) ? 1 : -1;
    x.strokeStyle = GOLD; x.lineWidth = 16;
    x.beginPath();
    x.moveTo(p[0], p[1]);
    x.quadraticCurveTo(p[0] + dir * 60, p[1] + 40, p[0] + dir * 96, p[1] + 96);
    x.stroke();
    for (let k = -1; k <= 1; k++) {
      x.lineWidth = 7;
      x.beginPath();
      x.moveTo(p[0] + dir * 96, p[1] + 96);
      x.lineTo(p[0] + dir * (96 + 34) + k * 26, p[1] + 96 + 34);
      x.stroke();
    }
  }
  // 龙首（柱顶处）
  const hp = spine[spine.length - 1];
  x.fillStyle = GOLD;
  x.beginPath(); x.ellipse(hp[0], hp[1], 46, 34, -0.15, 0, Math.PI * 2); x.fill();
  x.beginPath();
  x.moveTo(hp[0] + 30, hp[1] + 6); x.lineTo(hp[0] + 76, hp[1] - 12);
  x.lineTo(hp[0] + 76, hp[1] + 12); x.lineTo(hp[0] + 30, hp[1] + 34);
  x.closePath(); x.fill();
  x.strokeStyle = GOLD; x.lineWidth = 10;
  x.beginPath();
  x.moveTo(hp[0] - 10, hp[1] - 26); x.lineTo(hp[0] - 34, hp[1] - 66);
  x.moveTo(hp[0] + 12, hp[1] - 28); x.lineTo(hp[0] + 6, hp[1] - 72);
  x.stroke();
  // 云纹
  for (const t of [0.15, 0.5, 0.86]) {
    const p = spine[Math.floor(t * 120)];
    drawCloud(x, p[0] + (t > 0.5 ? 70 : -70), p[1] + 40, 44, 'rgba(232,194,104,0.6)');
  }
  return toTex(c, { repeatX: 1, repeatY: 1, aniso: 8 });
}

// ---------- 红漆（柱身打底） ----------
export function redLacquerTexture() {
  const w = 512, h = 512, c = makeCanvas(w, h), x = c.getContext('2d');
  const g = x.createLinearGradient(0, 0, w, 0);
  g.addColorStop(0, '#7d2318'); g.addColorStop(0.34, '#a83422');
  g.addColorStop(0.5, '#b23a26'); g.addColorStop(0.72, '#8f2a1c'); g.addColorStop(1, '#6d1e15');
  x.fillStyle = g; x.fillRect(0, 0, w, h);
  for (let i = 0; i < 90; i++) {
    const px = Math.random() * w;
    x.fillStyle = `rgba(${60 + Math.random() * 60},20,14,${0.05 + Math.random() * 0.07})`;
    x.fillRect(px, 0, 1 + Math.random() * 3, h);
  }
  noise(x, w, h, 0.045, 5);
  return toTex(c, { repeatX: 4, repeatY: 1, aniso: 8 });
}

// ---------- 匾额 ----------
export function plaqueTexture(text = '祈年殿') {
  const w = 512, h = 240, c = makeCanvas(w, h), x = c.getContext('2d');
  x.fillStyle = '#0a2b52'; x.fillRect(0, 0, w, h);
  // 回纹金框
  x.strokeStyle = '#d9b96a';
  x.lineWidth = 14; x.strokeRect(10, 10, w - 20, h - 20);
  x.lineWidth = 4; x.strokeRect(26, 26, w - 52, h - 52);
  // 四角团花
  for (const [cx, cy] of [[46, 46], [w - 46, 46], [46, h - 46], [w - 46, h - 46]]) {
    x.fillStyle = '#d9b96a';
    x.beginPath(); x.arc(cx, cy, 15, 0, 6.283); x.fill();
    x.fillStyle = '#0a2b52';
    x.beginPath(); x.arc(cx, cy, 8, 0, 6.283); x.fill();
  }
  // 金书
  x.fillStyle = '#eccd77';
  x.font = `bold 96px ${CJK}`;
  x.textAlign = 'center'; x.textBaseline = 'middle';
  x.shadowColor = 'rgba(255,232,168,0.6)'; x.shadowBlur = 10;
  x.fillText(text, w / 2, h / 2 + 4);
  x.shadowBlur = 0;
  return toTex(c, { repeatX: 1, repeatY: 1, aniso: 8 });
}

// ---------- 藻井 ----------
export function caissonTexture() {
  const w = 1024, h = 1024, c = makeCanvas(w, h), x = c.getContext('2d');
  x.fillStyle = '#123a63'; x.fillRect(0, 0, w, h);
  const cx = w / 2, cy = h / 2;
  for (let i = 6; i >= 1; i--) {
    const r = (i / 6) * w * 0.46;
    x.fillStyle = i % 2 ? '#0f4a36' : '#123a63';
    x.beginPath(); x.arc(cx, cy, r, 0, 6.283); x.fill();
    x.strokeStyle = '#e0bd63'; x.lineWidth = 9;
    x.beginPath(); x.arc(cx, cy, r, 0, 6.283); x.stroke();
    // 每环斗拱小方块
    const n = 6 + i * 4;
    for (let k = 0; k < n; k++) {
      const a = k / n * 6.283;
      x.fillStyle = 'rgba(224,189,99,0.55)';
      x.fillRect(cx + Math.cos(a) * r * 0.92 - 6, cy + Math.sin(a) * r * 0.92 - 6, 12, 12);
    }
  }
  // 中心金龙
  x.save(); x.translate(cx, cy);
  drawCoilDragon(x, 0, 0, w * 0.20, '#eed07f');
  x.restore();
  return toTex(c, { repeatX: 1, repeatY: 1, aniso: 8 });
}

// ---------- 地面 / 背景 ----------
export function groundTexture() {
  const w = 1024, h = 1024, c = makeCanvas(w, h), x = c.getContext('2d');
  x.fillStyle = '#7a736a'; x.fillRect(0, 0, w, h);
  const n = 16, sz = w / n;
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
    const v = 106 + ((i * 5 + j * 9) % 6) * 3;
    x.fillStyle = `rgb(${v},${v - 4},${v - 10})`;
    x.fillRect(i * sz + 1, j * sz + 1, sz - 2, sz - 2);
  }
  x.strokeStyle = 'rgba(40,36,32,0.45)'; x.lineWidth = 2;
  for (let i = 0; i <= n; i++) {
    x.beginPath(); x.moveTo(i * sz, 0); x.lineTo(i * sz, h); x.stroke();
    x.beginPath(); x.moveTo(0, i * sz); x.lineTo(w, i * sz); x.stroke();
  }
  noise(x, w, h, 0.07, 13);
  return toTex(c, { repeatX: 14, repeatY: 14 });
}
