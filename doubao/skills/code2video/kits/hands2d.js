// 积木：卡通手（普通脚本，挂在 window.KIT.hands）。手工、实验、操作示范里“有人在做”就靠它：没有手、东西自己动，学生对不上实际动作。
// 用法：KIT.hands.hand(ctx, x, y, ang, k, pose, mirror, opts)
//   (x, y) 是锚点——手上“干活”的那一点：捏 pinch 的指尖、握 grip 的指节、按 open 的掌心、勺子 spoon 的勺心；
//   ang 是手指朝向（屏幕角度，0 朝上、顺时针为正）；k 是缩放（手长约 115·k 像素，按透视算：k = 1.1 × 每毫米像素数）；
//   mirror 为 true 画左手（拇指在另一边）；opts.spoonRice 0–1 是勺里的米量，opts.skin / opts.sleeve 换颜色。
// 3D 片里把手的锚点放进三维、投影到屏幕再画，并按远近和别的东西一起排序，被挡住的就看不见（示例 examples/demo-zongzi）。
(function () {
  const K = (window.KIT = window.KIT || {});
  const ANCHOR = { open: [0, -10], grip: [0, -30], pinch: [-24, -62], spoon: [-12, -122] };
  const rr = (ctx, x, y, w, h, r) => { ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r); ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath(); };
  function hand(ctx, x, y, ang, k, pose = 'open', mirror = false, { spoonRice = 0, skin = '#f6cfaa', skinDark = '#b8805a', sleeve = '#7fb2e5', sleeveDark = '#4a80bb' } = {}) {
    const cap = (x1, y1, x2, y2, r) => { ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.strokeStyle = skinDark; ctx.lineWidth = 2 * r + 5; ctx.stroke(); ctx.strokeStyle = skin; ctx.lineWidth = 2 * r; ctx.stroke(); };
    ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.scale(mirror ? -k : k, k);
    const [ax, ay] = ANCHOR[pose] || ANCHOR.open; ctx.translate(-ax, -ay); ctx.lineJoin = 'round';
    ctx.fillStyle = sleeve; ctx.strokeStyle = sleeveDark; ctx.lineWidth = 3; rr(ctx, -34, 44, 68, 80, 14); ctx.fill(); ctx.stroke();
    ctx.fillStyle = skin; ctx.strokeStyle = skinDark; ctx.lineWidth = 3;
    if (pose === 'spoon') { // 勺子从拳头里伸出去
      ctx.lineCap = 'round'; ctx.strokeStyle = '#8e877b'; ctx.lineWidth = 13; ctx.beginPath(); ctx.moveTo(8, 30); ctx.lineTo(-8, -98); ctx.stroke(); ctx.strokeStyle = '#ebe7df'; ctx.lineWidth = 9; ctx.stroke();
      ctx.fillStyle = '#ebe7df'; ctx.strokeStyle = '#8e877b'; ctx.lineWidth = 3; ctx.beginPath(); ctx.ellipse(-12, -122, 25, 17, 0.1, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      if (spoonRice > 0.02) { ctx.fillStyle = '#fffdf6'; ctx.strokeStyle = 'rgba(170,160,135,0.9)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.ellipse(-12, -126, 21 * Math.sqrt(spoonRice), 12 * Math.sqrt(spoonRice), 0.1, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); }
      ctx.fillStyle = skin; ctx.strokeStyle = skinDark; ctx.lineWidth = 3;
    }
    if (pose === 'open') {
      ctx.beginPath(); ctx.moveTo(-27, 50); ctx.bezierCurveTo(-33, 20, -32, -20, -30, -42); ctx.quadraticCurveTo(-28, -64, -12, -65); ctx.lineTo(12, -65); ctx.quadraticCurveTo(28, -64, 30, -42); ctx.bezierCurveTo(32, -20, 33, 20, 27, 50); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.lineWidth = 2; ctx.strokeStyle = 'rgba(184,128,90,0.75)'; for (const fx of [-15, 0, 15]) { ctx.beginPath(); ctx.moveTo(fx, -63); ctx.lineTo(fx * 1.05, -30); ctx.stroke(); }
      cap(-24, 16, -48, -16, 10.5);
    } else if (pose === 'grip' || pose === 'spoon') {
      ctx.beginPath(); ctx.moveTo(-27, 50); ctx.bezierCurveTo(-33, 20, -32, -10, -30, -30); ctx.quadraticCurveTo(-26, -52, 0, -54); ctx.quadraticCurveTo(26, -52, 30, -30); ctx.bezierCurveTo(32, -10, 33, 20, 27, 50); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.lineWidth = 2; ctx.strokeStyle = 'rgba(184,128,90,0.75)'; for (const fx of [-15, 0, 15]) { ctx.beginPath(); ctx.moveTo(fx, -52); ctx.lineTo(fx, -32); ctx.stroke(); }
      cap(-26, 14, -36, -34, 10.5);
    } else { // pinch：拇指和食指捏在一起，其余三指握着
      ctx.beginPath(); ctx.moveTo(-26, 50); ctx.bezierCurveTo(-32, 25, -30, 0, -26, -10); ctx.lineTo(24, -12); ctx.bezierCurveTo(30, 0, 32, 25, 26, 50); ctx.closePath(); ctx.fill(); ctx.stroke();
      rr(ctx, -6, -38, 32, 32, 14); ctx.fill(); ctx.stroke();
      cap(-12, -6, -22, -56, 9.5); cap(-28, 22, -27, -50, 10.5);
    }
    ctx.restore();
  }
  // 按关键帧插值的手：track = [[时刻, 位置函数() → {x,y,z?}, 手势, 朝向, 远近偏移?], …]，返回 { p, pose, ang, dz }
  function at(track, t, lerp, ease) {
    let i = 0; while (i < track.length - 2 && t >= track[i + 1][0]) i++;
    const a = track[i], b = track[i + 1], u = ease(Math.max(0, Math.min(1, (t - a[0]) / Math.max(1e-6, b[0] - a[0])))), pa = a[1](), pb = b[1]();
    const p = { x: lerp(pa.x, pb.x, u), y: lerp(pa.y, pb.y, u), z: lerp(pa.z ?? 0, pb.z ?? 0, u) };
    return { p, pose: u < 0.5 ? a[2] : b[2], ang: lerp(a[3], b[3], u), dz: lerp(a[4] || 0, b[4] || 0, u) };
  }
  K.hands = { hand, at, ANCHOR };
})();
