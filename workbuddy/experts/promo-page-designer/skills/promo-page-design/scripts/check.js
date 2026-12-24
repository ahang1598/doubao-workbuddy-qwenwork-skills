// 宣传页可读性检查：在 agent-browser 里对当前视口执行，返回问题列表（空数组即通过）。
// 用法：agent-browser --session promo eval "$(cat scripts/check.js)"
// 返回 {url, y, bottom, checked, issues}；通过 = url 是被测页面、checked > 0、issues 为空。
(() => {
  const MIN_FONT = 13;
  const L = (c) => { c = c / 255; return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
  const lum = (a) => 0.2126 * L(a[0]) + 0.7152 * L(a[1]) + 0.0722 * L(a[2]);
  const rgb = (s) => { const m = s.match(/[\d.]+/g); return m ? m.map(Number) : [0, 0, 0, 0]; };
  const bgOf = (el) => {
    for (let e = el; e; e = e.parentElement) {
      const cs = getComputedStyle(e), c = rgb(cs.backgroundColor);
      if (c.length < 4 || c[3] > 0.5) return c;
      if (cs.backgroundImage && cs.backgroundImage !== "none") return null;
    }
    return [255, 255, 255];
  };
  const out = [], vw = innerWidth;
  let checked = 0;
  const opacityOf = (el) => { let o = 1; for (let e = el; e; e = e.parentElement) o *= +getComputedStyle(e).opacity; return o; };
  document.querySelectorAll("body *").forEach((el) => {
    let t = ""; for (const n of el.childNodes) if (n.nodeType === Node.TEXT_NODE) t += n.textContent; t = t.trim();
    if (!t || el.closest(".dl-toast")) return;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.bottom < 0 || r.top > innerHeight) return;
    checked++;
    const cs = getComputedStyle(el), s = t.slice(0, 18), fs = parseFloat(cs.fontSize);
    if (opacityOf(el) < 0.05 || cs.visibility === "hidden") out.push("transparent: " + s);
    if (r.right > vw + 1) out.push("overflow: " + s);
    if (fs < MIN_FONT) out.push("small-text " + fs + "px: " + s);
    const b = bgOf(el);
    if (b) {
      const l1 = lum(rgb(cs.color)), l2 = lum(b), cr = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
      if (cr < (fs >= 24 ? 3 : 4.5)) out.push("low-contrast " + cr.toFixed(2) + ": " + s);
    }
  });
  const root = document.documentElement;
  if (root.scrollWidth > vw + 1) out.push("page-horizontal-overflow " + root.scrollWidth);
  if (!checked) out.push("no-content");
  return { url: location.href, y: Math.round(scrollY), bottom: scrollY + innerHeight >= root.scrollHeight - 2, checked, issues: [...new Set(out)].slice(0, 40) };
})()
