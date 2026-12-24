// 地图镜头的道具：film.json 地图幕里写 props，统一流水线把它接进地图引擎（custom.js），不用写代码。
// 在地图引擎的页面里运行，用引擎的全局（ctx、W、H、COL、txt、sm、ramp）和 api.MAP。位置按地名算（史书没给坐标的东西都是示意）。
//   { "kind": "chase", "ch": "牒", "go": ["liangzhou", "guazhou"], "line": 2, "until": 3, "color": "red" }   追来的人或公文：圆圈里一个字，虚线追过去
//   { "kind": "party", "chs": ["琳", "整"], "go": ["liangzhou", "guazhou"], "line": 1, "until": 3 }          同行的人：跟在后面几步
//   { "kind": "beacons", "n": 5, "from": "guazhou", "to": "mohe", "line": 1, "label": "五烽", "alert": 1, "alertLine": 2 }  一排烽燧，alert 第几座出事
//   { "kind": "icon", "icon": "gate", "at": "guazhou", "dy": -60, "line": 1, "until": 3, "label": "玉门关" }  事件图标
//     icon：gate 关口、beacon 烽燧、arrow 飞来的箭、tear 撕开的公文、scroll 公文、water 打翻的水袋、horse 马、oasis 水池青草、camp 营帐、fire 火、seal 印（写 ch）
(function () {
  const P = (window.MAPPROPS = {});
  const clamp01 = x => Math.max(0, Math.min(1, x));
  const lineAt = (s, k, end) => { const L = s.lines[Math.max(0, Math.min(s.lines.length - 1, (k || 1) - 1))]; return L ? (end ? L.b : L.a) : (end ? s.t1 : s.t0); };
  const pop = (t, t0) => { const u = clamp01((t - t0) / 0.35); if (u <= 0) return 0; const c1 = 1.70158; return 1 + (c1 + 1) * Math.pow(u - 1, 3) + c1 * Math.pow(u - 1, 2); };
  const vis = (t, t0, t1) => sm(ramp(t, t0, t0 + 0.3)) * (t1 == null ? 1 : 1 - sm(ramp(t, t1 - 0.3, t1)));
  const colorOf = c => ({ red: COL.gold, blue: '#2E5E8C', green: '#2F7A4F', ink: COL.ink, dim: COL.dim }[c] || c || COL.gold);
  const EARTH = '#8C6A48', EARTH2 = '#6E5236';
  const G = {
    gate(k) {
      ctx.fillStyle = EARTH; ctx.strokeStyle = COL.ink; ctx.lineWidth = 2.5;
      ctx.beginPath(); ctx.rect(-38, -34, 76, 34); ctx.fill(); ctx.stroke();
      ctx.fillStyle = COL.ink; for (let i = 0; i < 5; i++) ctx.fillRect(-38 + i * 16.5, -43, 9, 9);
      ctx.fillStyle = '#1b140d'; ctx.beginPath(); ctx.moveTo(-11, 0); ctx.lineTo(-11, -15); ctx.arc(0, -15, 11, Math.PI, 0); ctx.lineTo(11, 0); ctx.closePath(); ctx.fill();
    },
    beacon(k, t, u, p) {
      const lit = p && p.litAt != null ? clamp01((t - p.litAt) / 0.6) : 0;   // 平时不点火；出事那一座才燃起来
      ctx.fillStyle = EARTH; ctx.strokeStyle = COL.ink; ctx.lineWidth = 2.2;
      ctx.beginPath(); ctx.moveTo(-16, 0); ctx.lineTo(-10, -44); ctx.lineTo(10, -44); ctx.lineTo(16, 0); ctx.closePath(); ctx.fill(); ctx.stroke();
      if (lit > 0) {
        const f = 0.75 + 0.25 * Math.sin(t * 13) * Math.sin(t * 7.3);
        ctx.globalAlpha *= lit; ctx.fillStyle = '#E8792B'; ctx.beginPath(); ctx.moveTo(-8, -44); ctx.quadraticCurveTo(-10, -62 * f, 0, -74 * f); ctx.quadraticCurveTo(10, -62 * f, 8, -44); ctx.closePath(); ctx.fill();
        ctx.fillStyle = '#F6C24B'; ctx.beginPath(); ctx.moveTo(-4, -44); ctx.quadraticCurveTo(-4, -55, 0, -62 * f); ctx.quadraticCurveTo(4, -55, 4, -44); ctx.closePath(); ctx.fill();
      }
    },
    arrow(k, t, u) {
      const x0 = 120, y0 = -70, e = 1 - Math.pow(1 - clamp01(u * 1.6), 3), x = x0 * (1 - e), y = y0 * (1 - e);
      ctx.strokeStyle = COL.ink; ctx.lineWidth = 3.5; ctx.lineCap = 'round';
      const ang = Math.atan2(-y0, -x0);
      ctx.beginPath(); ctx.moveTo(x + Math.cos(ang) * -60, y + Math.sin(ang) * -60); ctx.lineTo(x, y); ctx.stroke();
      ctx.fillStyle = COL.ink; ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.beginPath(); ctx.moveTo(6, 0); ctx.lineTo(-10, -6); ctx.lineTo(-10, 6); ctx.closePath(); ctx.fill();
      ctx.strokeStyle = COL.gold; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(-54, 0); ctx.lineTo(-62, -7); ctx.moveTo(-54, 0); ctx.lineTo(-62, 7); ctx.stroke(); ctx.restore();
      if (e >= 1) { ctx.strokeStyle = COL.gold; ctx.lineWidth = 3; for (let i = 0; i < 6; i++) { const a = i * Math.PI / 3; ctx.beginPath(); ctx.moveTo(Math.cos(a) * 10, Math.sin(a) * 10); ctx.lineTo(Math.cos(a) * 20, Math.sin(a) * 20); ctx.stroke(); } }
    },
    tear(k, t, u) {
      const sp = sm(clamp01(u * 1.4)) * 26, rot = sm(clamp01(u * 1.4)) * 0.35;
      for (const side of [-1, 1]) {
        ctx.save(); ctx.translate(side * sp, sp * 0.4); ctx.rotate(side * rot);
        ctx.fillStyle = '#F4ECD8'; ctx.strokeStyle = COL.ink; ctx.lineWidth = 2;
        ctx.beginPath();
        if (side < 0) { ctx.moveTo(0, -40); ctx.lineTo(-34, -40); ctx.lineTo(-34, 40); ctx.lineTo(0, 40); for (let i = 0; i <= 8; i++) ctx.lineTo(i % 2 ? -6 : 3, 40 - i * 10); }
        else { ctx.moveTo(0, -40); ctx.lineTo(34, -40); ctx.lineTo(34, 40); ctx.lineTo(0, 40); for (let i = 0; i <= 8; i++) ctx.lineTo(i % 2 ? -6 : 3, 40 - i * 10); }
        ctx.closePath(); ctx.fill(); ctx.stroke();
        ctx.strokeStyle = 'rgba(30,25,19,0.55)'; ctx.lineWidth = 2; for (let r = 0; r < 4; r++) { ctx.beginPath(); ctx.moveTo(side * 8, -26 + r * 14); ctx.lineTo(side * 28, -26 + r * 14); ctx.stroke(); }
        if (side > 0) { ctx.fillStyle = COL.gold; ctx.fillRect(12, 16, 16, 16); }
        ctx.restore();
      }
    },
    scroll(k) {
      ctx.fillStyle = '#F4ECD8'; ctx.strokeStyle = COL.ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.rect(-26, -32, 52, 64); ctx.fill(); ctx.stroke();
      ctx.fillStyle = EARTH2; ctx.fillRect(-30, -36, 60, 7); ctx.fillRect(-30, 29, 60, 7);
      ctx.strokeStyle = 'rgba(30,25,19,0.55)'; for (let i = 0; i < 4; i++) { ctx.beginPath(); ctx.moveTo(14 - i * 9, -22); ctx.lineTo(14 - i * 9, 16); ctx.stroke(); }
      ctx.fillStyle = COL.gold; ctx.fillRect(-20, 10, 12, 12);
    },
    water(k, t, u) {
      ctx.save(); ctx.rotate(-0.9 * sm(clamp01(u * 2)));
      ctx.fillStyle = EARTH; ctx.strokeStyle = COL.ink; ctx.lineWidth = 2.2;
      ctx.beginPath(); ctx.moveTo(-6, -36); ctx.lineTo(6, -36); ctx.quadraticCurveTo(30, -10, 22, 18); ctx.quadraticCurveTo(0, 32, -22, 18); ctx.quadraticCurveTo(-30, -10, -6, -36); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.restore();
      if (u > 0.3) { ctx.fillStyle = '#4C86B8'; for (let i = 0; i < 7; i++) { const v = clamp01(u * 1.5 - 0.4 - i * 0.07); if (v <= 0) continue; ctx.globalAlpha = (1 - v) * 0.9; ctx.beginPath(); ctx.ellipse(-30 - i * 6, -20 + v * 60 + i * 4, 4, 6, 0, 0, Math.PI * 2); ctx.fill(); } ctx.globalAlpha = 1; }
    },
    horse(k, t) {
      const b = Math.sin(t * 6) * 2; ctx.fillStyle = '#7A3A22'; ctx.strokeStyle = '#7A3A22'; ctx.lineWidth = 5; ctx.lineCap = 'round';
      ctx.beginPath(); ctx.ellipse(0, -30 + b, 30, 13, 0, 0, Math.PI * 2); ctx.fill();
      ctx.beginPath(); ctx.moveTo(22, -36 + b); ctx.lineTo(36, -58 + b); ctx.stroke(); ctx.beginPath(); ctx.ellipse(42, -60 + b, 11, 6, -0.4, 0, Math.PI * 2); ctx.fill();
      const lg = Math.sin(t * 6) * 6; ctx.beginPath(); ctx.moveTo(-20, -22 + b); ctx.lineTo(-22 - lg, 0); ctx.moveTo(-10, -22 + b); ctx.lineTo(-8 + lg, 0); ctx.moveTo(14, -22 + b); ctx.lineTo(12 - lg, 0); ctx.moveTo(22, -22 + b); ctx.lineTo(24 + lg, 0); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-28, -34 + b); ctx.quadraticCurveTo(-42, -30, -40, -14); ctx.stroke();
    },
    oasis(k) {
      ctx.fillStyle = '#5B93BF'; ctx.beginPath(); ctx.ellipse(0, 0, 34, 13, 0, 0, Math.PI * 2); ctx.fill(); ctx.strokeStyle = 'rgba(255,255,255,0.6)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.ellipse(-6, -3, 16, 4, 0, 0, Math.PI * 2); ctx.stroke();
      ctx.strokeStyle = '#3F7D3A'; ctx.lineWidth = 3; for (const [x, s] of [[-38, 1], [36, -1], [-24, 1], [26, 1]]) { ctx.beginPath(); ctx.moveTo(x, 2); ctx.quadraticCurveTo(x + 4 * s, -14, x + 8 * s, -22); ctx.moveTo(x, 2); ctx.quadraticCurveTo(x - 2 * s, -12, x - 6 * s, -18); ctx.stroke(); }
    },
    camp(k) { ctx.fillStyle = '#C9B48A'; ctx.strokeStyle = COL.ink; ctx.lineWidth = 2.2; ctx.beginPath(); ctx.moveTo(-34, 0); ctx.lineTo(0, -40); ctx.lineTo(34, 0); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.fillStyle = '#2a2017'; ctx.beginPath(); ctx.moveTo(-8, 0); ctx.lineTo(0, -16); ctx.lineTo(8, 0); ctx.closePath(); ctx.fill(); },
    fire(k, t) { const f = 0.8 + 0.2 * Math.sin(t * 11); ctx.fillStyle = '#E2602A'; ctx.beginPath(); ctx.moveTo(-16, 0); ctx.quadraticCurveTo(-22, -26 * f, 0, -48 * f); ctx.quadraticCurveTo(22, -26 * f, 16, 0); ctx.closePath(); ctx.fill(); ctx.fillStyle = '#F7C548'; ctx.beginPath(); ctx.moveTo(-7, 0); ctx.quadraticCurveTo(-8, -16, 0, -28 * f); ctx.quadraticCurveTo(8, -16, 7, 0); ctx.closePath(); ctx.fill(); },
    seal(k, t, u, p) { ctx.fillStyle = COL.gold; ctx.fillRect(-26, -26, 52, 52); ctx.strokeStyle = '#F4ECD8'; ctx.lineWidth = 3; ctx.strokeRect(-20, -20, 40, 40); ctx.font = `800 34px ${FONT.sans}`; ctx.fillStyle = '#F4ECD8'; ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic'; ctx.fillText(p.ch || '禁', 0, 12); },   // 印章里的字是图案的一部分，不登记给质检（坐标在图标自己的原点上）
  };
  // 标签：浅色小牌子垫底再写字（压在地形上也看得清）
  function tag(text, x, y, a) {
    y = Math.min(y, LAYOUT.subY - 90);   // 不压进字幕带
    ctx.save(); ctx.globalAlpha *= a; ctx.font = `600 28px ${FONT.sans}`;
    const w = ctx.measureText(text).width + 24, h = 40;
    ctx.fillStyle = 'rgba(246,239,222,0.94)'; ctx.strokeStyle = COL.dim; ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.roundRect(x - w / 2, y - h / 2, w, h, 9); ctx.fill(); ctx.stroke(); ctx.restore();
    txt(text, x, y + 10, { size: 28, wt: 600, color: COL.ink, align: 'center', a, role: 'label', bg: '#F6EFDE' });   // 地图上的字不小于 28px（质检规则）
  }
  function icon(p, x, y, t, t0, a, k) {
    const s = pop(t, t0); if (a <= 0.003 || s <= 0) return;
    ctx.save(); ctx.globalAlpha *= a; ctx.translate(x, y); ctx.scale(k * s, k * s);
    const f = G[p.icon]; if (f) f(k, t, t - t0, p, a); ctx.restore();
    if (p.label) tag(p.label, x, y + 40 * k, a);
  }
  P.draw = (props, t, s, A, c, api) => {
    const M = api.MAP, K = 1.35;   // 图标默认放大一点，整幅地图上也看得见
    for (const p of props) {
      const t0 = p.line ? lineAt(s, p.line) : s.t0 + 0.4, t1 = p.until ? lineAt(s, p.until, true) : null, a = A * vis(t, t0, t1 == null ? null : t1 + 0.6);
      if (a <= 0.003) continue;
      if (p.kind === 'chase' || p.kind === 'party') {
        const go = p.go || [], ta = t0, tb = p.until ? lineAt(s, p.until, true) : s.t1 - 0.5;
        const chs = p.kind === 'party' ? (p.chs || ['从']) : [p.ch || '追'];
        chs.forEach((ch, i) => {
          const lag = p.kind === 'party' ? (i + 1) * (p.lag || 0.5) : 0;
          const path = go.map((id, j) => [ta + lag + (tb - ta) * j / Math.max(1, go.length - 1), id]);
          M.march(t, c, { ch, color: p.kind === 'party' ? colorOf(p.color || 'dim') : colorOf(p.color || 'red'), path, dashed: p.kind === 'chase', keep: 1, a });
        });
      } else if (p.kind === 'beacons') {
        const [ax, ay] = M.at(p.from, c), [bx, by] = M.at(p.to, c), n = p.n || 5;   // MAP.at 返回 [x, y]
        for (let i = 0; i < n; i++) {
          const u = (i + 1) / (n + 1), x = ax + (bx - ax) * u, y = ay + (by - ay) * u - 18, ti = t0 + i * 0.25;
          const alert = p.alert === i + 1 && p.alertLine ? lineAt(s, p.alertLine) : null;
          icon({ icon: 'beacon', litAt: alert != null && t >= alert ? alert : null }, x, y, t, ti, a, 0.9 * K);
          if (alert != null && t >= alert) icon({ icon: 'arrow' }, x + 34, y - 14, t, alert, a, K);
        }
        if (p.label) tag(p.label, ax + (bx - ax) * 0.5 + 40, ay + (by - ay) * 0.5 + 44, a);
      } else {
        const [px, py] = M.at(p.at, c, p.dX || 0, p.dY || 0);
        icon(p, px + (p.dx || 0), py + (p.dy || 0), t, t0, a, (p.scale || 1) * K);
      }
    }
  };
})();
