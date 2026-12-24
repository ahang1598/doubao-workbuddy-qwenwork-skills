// 首屏布局签名：把首屏切成 4 列 × 6 行，每格记它被什么占着。用于比较几个方向的首屏草图是否真的不同。
// 用法：agent-browser --session promo eval "$(cat scripts/layout.js)"
// 格子：I 图片（img/video/canvas、背景图、或带 data-img 的色块）  H 大字  t 普通文字  G 图形（svg）  B 色块  . 空
(() => {
  scrollTo(0, 0);
  const C = 4, R = 6, vw = innerWidth, vh = innerHeight, big = Math.min(vw, vh) * 0.08;
  const kind = (x, y) => {
    for (const el of document.elementsFromPoint(x, y)) {
      if (el === document.documentElement || el === document.body) break;
      if (el.closest(".dl-toast")) continue;
      const s = getComputedStyle(el);
      if (s.visibility === "hidden" || Number(s.opacity) < 0.05) continue;
      if (el.closest("[data-img]") || /^(IMG|VIDEO|CANVAS|PICTURE)$/.test(el.tagName) || /url\(/.test(s.backgroundImage)) return "I";
      if ([...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) return parseFloat(s.fontSize) >= big ? "H" : "t";
      if (el.closest("svg")) return "G";
      if (!/rgba\(0, 0, 0, 0\)|transparent/.test(s.backgroundColor) && el.getBoundingClientRect().width < vw * 0.95) return "B";
    }
    return ".";
  };
  const rank = { I: 5, H: 4, t: 3, G: 2, B: 1, ".": 0 };
  const rows = [];
  for (let r = 0; r < R; r++) {
    let row = "";
    for (let c = 0; c < C; c++) {
      const cw = vw / C, ch = vh / R, pts = [[0.5, 0.5], [0.25, 0.3], [0.75, 0.3], [0.25, 0.7], [0.75, 0.7]];
      const ks = pts.map(([a, b]) => kind((c + a) * cw, (r + b) * ch));
      row += ks.sort((a, b) => rank[b] - rank[a])[0];
    }
    rows.push(row);
  }
  return { url: location.href, size: vw + "x" + vh, grid: rows.join("/") };
})()
