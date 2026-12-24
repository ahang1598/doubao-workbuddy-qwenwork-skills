// 自定义画面：剧本里的版式表达不了时才写。剧本里写 { "type": "custom", "custom": "函数名", "lines": [...] }，
// 或者给任何一幕加 "custom": "函数名"（叠在这一幕上面）。函数每一帧都会被调用：
//   t：当前秒数；s：这一幕（s.t0、s.t1 起止，s.lines[i].a / .b 每句字幕的起止）；A：这一幕的显隐（0–1，所有透明度都乘它）；
//   box：这一幕的舞台 { x0, x1, y0, y1 }（已经让出了上方公式、侧边卡片和字幕）；api：{ ST 剧本, stageOf(幕), IMG 图片 }
// 能用的画图函数见 references/engine-api.md：txt、panel、line、arrow、glow、texLayout + texDraw（公式）、vizPlot、vizChip、vizPerson、env、ramp、sm…
// 规矩：画面只由 t 决定（不用 Date.now、Math.random，随机用 rng(种子)），字用 txt 或 texDraw 写（质检才看得见），字号不小于 28。
// 画面上出现算出来的数，从 api.ST.vars 里取（剧本 vars 算好的值），用 vizFmt(值, '万1') 这类格式写成字；不要在这里重抄常数。
window.CUSTOM = {
  // 例：一张纸对折 n 次的厚度计数器
  // fold(t, s, A, box, api) {
  //   const n = Math.min(42, Math.floor(ramp(t, s.lines[0].a, s.lines[s.lines.length - 1].b) * 43));
  //   txt(`第 ${n} 次`, (box.x0 + box.x1) / 2, box.y0 + 120, { size: 96, fam: FONT.didot, color: COL.gold, align: 'center', a: A, role: 'label' });
  // },
};
