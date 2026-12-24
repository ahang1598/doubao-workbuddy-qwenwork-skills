// 《玄奘出关》自由画面幕：昼伏夜行。水墨夜色，三个人影（玄奘背经笈，两名弟子暗中护送）沿山脚夜行。画面只由 u 决定。
const { ctx, W, H, sm, ramp, lerp, rng } = FILM;

// 远山：几层水墨山影，越远越淡
function ridge(y0, amp, seed, color, shift) {
  const r = rng(seed), ph = [r() * 6, r() * 6, r() * 6];
  ctx.fillStyle = color; ctx.beginPath(); ctx.moveTo(0, H);
  for (let x = 0; x <= W; x += 8) {
    const X = x + shift;
    const y = y0 - amp * (0.55 * Math.sin(X / 260 + ph[0]) + 0.3 * Math.sin(X / 110 + ph[1]) + 0.15 * Math.sin(X / 47 + ph[2]));
    ctx.lineTo(x, y);
  }
  ctx.lineTo(W, H); ctx.closePath(); ctx.fill();
}
// 一个行人的剪影：x 是脚下位置，k 缩放，step 走路相位；pack 为 true 时背经笈、拄锡杖
function walker(x, y, k, step, pack) {
  const bob = Math.abs(Math.sin(step)) * 4 * k, sw = Math.sin(step) * 10 * k;
  ctx.save(); ctx.translate(x, y - bob); ctx.fillStyle = '#0d0c10'; ctx.strokeStyle = '#0d0c10'; ctx.lineCap = 'round';
  ctx.lineWidth = 9 * k; ctx.beginPath(); ctx.moveTo(-4 * k, -40 * k); ctx.lineTo(-4 * k - sw, 0); ctx.moveTo(4 * k, -40 * k); ctx.lineTo(4 * k + sw, 0); ctx.stroke();   // 腿
  ctx.beginPath(); ctx.moveTo(-26 * k, -36 * k); ctx.quadraticCurveTo(-30 * k, -110 * k, 0, -128 * k); ctx.quadraticCurveTo(30 * k, -110 * k, 24 * k, -36 * k); ctx.closePath(); ctx.fill();   // 僧袍
  ctx.beginPath(); ctx.arc(2 * k, -146 * k, 17 * k, 0, Math.PI * 2); ctx.fill();   // 头
  if (pack) {
    ctx.fillRect(-46 * k, -132 * k, 26 * k, 82 * k);                              // 经笈
    ctx.beginPath(); ctx.moveTo(-58 * k, -136 * k); ctx.quadraticCurveTo(-34 * k, -176 * k, -8 * k, -136 * k); ctx.lineWidth = 5 * k; ctx.stroke();   // 笈上的伞盖
    ctx.lineWidth = 5 * k; ctx.beginPath(); ctx.moveTo(30 * k, -120 * k); ctx.lineTo(42 * k + sw * 0.3, 4 * k); ctx.stroke();   // 锡杖
    ctx.beginPath(); ctx.arc(29 * k, -126 * k, 7 * k, 0, Math.PI * 2); ctx.stroke();
  }
  ctx.restore();
}

FILM.scene('night', (u, shot) => {
  // 夜空
  const g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#141a2b'); g.addColorStop(0.6, '#2a2c38'); g.addColorStop(1, '#3a352c');
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  const r = rng(7);
  for (let i = 0; i < 90; i++) { const x = r() * W, y = r() * 520, tw = 0.4 + 0.6 * Math.abs(Math.sin(u * (0.8 + r()) + i)); ctx.fillStyle = `rgba(240,235,215,${0.25 + 0.5 * tw * r()})`; ctx.fillRect(x, y, 2.2, 2.2); }
  // 月亮和月晕
  const mx = 1460, my = 210, halo = ctx.createRadialGradient(mx, my, 40, mx, my, 260); halo.addColorStop(0, 'rgba(240,232,200,0.35)'); halo.addColorStop(1, 'rgba(240,232,200,0)');
  ctx.fillStyle = halo; ctx.fillRect(mx - 260, my - 260, 520, 520); ctx.fillStyle = '#efe6c8'; ctx.beginPath(); ctx.arc(mx, my, 64, 0, Math.PI * 2); ctx.fill();
  // 远山三层，慢慢平移
  ridge(560, 90, 11, 'rgba(70,72,86,0.55)', u * 6);
  ridge(650, 110, 23, 'rgba(48,48,58,0.8)', u * 14);
  ridge(760, 70, 37, '#22201f', u * 26);
  // 地面
  ctx.fillStyle = '#191714'; ctx.fillRect(0, 800, W, H - 800);
  // 三个人影：领头的背经笈拄锡杖，后面两人隔几步跟着
  const x0 = lerp(380, 980, u / shot.len);
  walker(x0, 812, 1.05, u * 3.2, true);
  walker(x0 - 170, 816, 0.95, u * 3.2 + 1.3, false);
  walker(x0 - 300, 818, 0.92, u * 3.2 + 2.4, false);
  // 一盏远处的烽火（不敢靠近）
  const f = 0.6 + 0.4 * Math.sin(u * 7) * Math.sin(u * 3.1);
  ctx.fillStyle = `rgba(255,170,80,${0.55 * f})`; ctx.beginPath(); ctx.arc(1720, 690, 7, 0, Math.PI * 2); ctx.fill();
  const fh = ctx.createRadialGradient(1720, 690, 0, 1720, 690, 70); fh.addColorStop(0, `rgba(255,150,60,${0.25 * f})`); fh.addColorStop(1, 'rgba(255,150,60,0)'); ctx.fillStyle = fh; ctx.fillRect(1650, 620, 140, 140);
  FILM.text('示意', FILM.SAFE.x1 - 60, FILM.SAFE.y0 + 40, { size: 28, weight: 500, color: 'rgba(240,235,215,0.6)', shadow: 0 });   // 离安全区边再留 30 像素：画面缓慢推拉时字会往外挪一点
});
