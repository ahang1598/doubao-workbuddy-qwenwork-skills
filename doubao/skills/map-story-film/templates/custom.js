// 自定义画面：剧本里的版式表达不了时才写。剧本里写 { "type": "custom", "custom": "函数名", "lines": [...] }，
// 或者给任何一幕加 "custom": "函数名"（叠在这一幕上面）。函数每一帧都会被调用：
//   t：当前秒数；s：这一幕（s.t0、s.t1 起止，s.lines[i].a / .b 每句字幕的起止）；A：这一幕的显隐（0–1，所有透明度都乘它）；
//   c：地图镜头（这一幕有地图时）；api：{ MAP, at(地名, c) → 屏幕坐标, chip(字, x, y, a) 小注, IMG 图片 }
// 能用的画图函数见 references/engine-api.md（txt、panel、line、arrow、glow、quoteCard、env、ramp、sm…）。
// 规矩：画面只由 t 决定（不用 Date.now、Math.random），字用 txt 写（质检才看得见），字号不小于 28。
window.CUSTOM = {
  // 例：四夜五日的计数（沙漠一幕）
  // desert(t, s, A, c, api) {
  //   const u = ramp(t, s.lines[0].a, s.lines[s.lines.length - 1].b), day = Math.min(5, 1 + Math.floor(u * 5));
  //   txt(`第 ${day} 日`, W / 2, H * 0.4, { size: 120, fam: FONT.didot, color: COL.gold, align: 'center', a: A, role: 'label' });
  // },
};
