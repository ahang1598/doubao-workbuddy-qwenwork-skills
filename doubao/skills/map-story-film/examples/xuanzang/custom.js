// 《玄奘西行》的自定义画面：莫贺延碛一幕，最后一句字幕时在画面左上角数“第几日”，写着“四夜五日 无一滴沾喉”。
window.CUSTOM = {
  thirst(t, s, A) {
    const L = s.lines[3];                                   // 第 4 句：四夜五日，滴水未进
    const a = A * env(t, L.a - 0.2, s.t1 + 0.3, 0.5, 0.6);
    if (a <= 0.003) return;
    const day = Math.min(5, 1 + Math.floor(ramp(t, L.a, L.b - 0.3) * 5));
    const x = LAYOUT.safe.x0 + 40, y = 190, w = 330, h = 190;
    panel(x, y, w, h, a);
    txt(`第 ${day} 日`, x + w / 2, y + 100, { size: 72, fam: FONT.serif, wt: 700, color: COL.gold, align: 'center', a, role: 'label', bg: PANEL_BG });
    txt('四夜五日 无一滴沾喉', x + w / 2, y + 156, { size: 28, fam: FONT.serif, color: COL.dim, align: 'center', a, role: 'label', bg: PANEL_BG });
  },
};
