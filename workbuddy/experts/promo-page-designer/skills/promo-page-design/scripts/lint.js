// 设计默认做法检查：在 agent-browser 里执行，每种视口各跑一次（脚本会先回到页面顶部）。
// 用法：agent-browser --session promo eval "$(cat scripts/lint.js)"
// 返回 {url, size, must, explain}：must 必须清零；explain 里的项要么改掉，要么在交付说明写清理由。
(() => {
  scrollTo(0, 0);
  const vw = innerWidth, vh = innerHeight, A = vw * vh;
  const found = {};
  const LABEL = {
    "no-hero": "首屏没有主角", "split-hero": "首屏是左字右图",
    "nested-card": "卡片里套卡片", "gradient-text": "渐变文字", "eyebrow": "标题上方的小眉标",
    "side-stripe": "单侧彩色边线", "emoji-icon": "表情符号当图标", "uniform-fade": "滚动出现全是同一种淡入上移",
    "repeated-reveal": "同一种出现方式用了 4 次以上", "no-scroll-driven": "没有跟着滚动变化的一段",
    "no-motion": "页面没有任何动效", "svg-drawing": "大块 SVG 插画（不能是商品、食物、人物）",
    "radius-mix": "圆角值超过 2 种", "stack-hero": "首屏是居中标题压在一张图上方（上字下图）",
    "all-centered": "全页文字几乎都居中排", "desktop-empty": "宽屏下首屏内容挤在中间，两侧大片空白"
  };
  const desc = (el) => {
    if (!el || !el.tagName) return "";
    const name = el.tagName.toLowerCase(), cls = el.classList && el.classList.length ? "." + el.classList[0] : "";
    const words = (el.innerText || el.getAttribute("alt") || "").split(/\s+/).join(" ").trim().slice(0, 14);
    return words ? `${name}${cls}「${words}」` : name + cls;
  };
  const add = (k, el, note) => { const l = (found[k] = found[k] || []); if (l.length < 3) l.push((desc(el) + (note ? " " + note : "")).trim()); else l.n = (l.n || 3) + 1; };
  const cs = (el) => getComputedStyle(el);
  const vis = (el) => { const s = cs(el); return s.display !== "none" && s.visibility !== "hidden" && +s.opacity > 0.05; };
  const ownText = (el) => { let t = ""; for (const n of el.childNodes) if (n.nodeType === Node.TEXT_NODE) t += n.textContent; return t.trim(); };
  const isImg = (el) => /^(IMG|VIDEO|CANVAS|PICTURE)$/.test(el.tagName) || /url\(/.test(cs(el).backgroundImage);
  const clipArea = (r) => Math.max(0, Math.min(r.right, vw) - Math.max(r.left, 0)) * Math.max(0, Math.min(r.bottom, vh) - Math.max(r.top, 0));
  const transparent = (c) => /rgba\(0, 0, 0, 0\)|transparent/.test(c);
  const all = [...document.querySelectorAll("body *")].filter((el) => !el.closest(".dl-toast,script,style"));
  const first = all.filter((el) => { const r = el.getBoundingClientRect(); return r.width && r.bottom > 0 && r.top < vh && vis(el); });

  // 首屏主角
  let bigImg = null, bigImgA = 0, bigText = null, bigFs = 0, imgSum = 0;
  first.forEach((el) => {
    if (isImg(el)) { const a = clipArea(el.getBoundingClientRect()); if (!el.parentElement.closest("img,video,canvas,picture")) imgSum += a; if (a > bigImgA) { bigImgA = a; bigImg = el; } }
    if (ownText(el)) { const f = parseFloat(cs(el).fontSize); if (f > bigFs) { bigFs = f; bigText = el; } }
  });
  const shelf = first.filter(isImg).filter((el) => clipArea(el.getBoundingClientRect()) / A >= 0.02).length >= 4 && imgSum / A >= 0.25;
  if (bigImgA / A < 0.4 && bigFs < vw * 0.12 && !shelf) add("no-hero", document.body, `最大图占首屏 ${Math.round((bigImgA / A) * 100)}%，最大字 ${bigFs}px`);

  // 左字右图：首屏最大的标题和最大的图左右并排
  const heads = first.filter((el) => ownText(el) && parseFloat(cs(el).fontSize) >= Math.max(24, bigFs * 0.6));
  if (bigImg && bigImgA / A >= 0.12 && heads.length) {
    const ir = bigImg.getBoundingClientRect();
    const hr = heads.map((h) => h.getBoundingClientRect()).reduce((a, r) => ({ left: Math.min(a.left, r.left), right: Math.max(a.right, r.right), top: Math.min(a.top, r.top), bottom: Math.max(a.bottom, r.bottom) }));
    const apart = hr.right <= ir.left + vw * 0.05 || ir.right <= hr.left + vw * 0.05;
    const ov = Math.min(hr.bottom, ir.bottom) - Math.max(hr.top, ir.top);
    if (apart && ov > Math.min(hr.bottom - hr.top, ir.bottom - ir.top) * 0.4) add("split-hero", bigImg);
  }

  // 上字下图：首屏标题整体在最大图的上方、横向居中，且不压在图上
  if (bigImg && heads.length) {
    const ir = bigImg.getBoundingClientRect();
    const hb = Math.max(...heads.map((h) => h.getBoundingClientRect().bottom));
    const centered = heads.every((h) => cs(h).textAlign === "center" || Math.abs((h.getBoundingClientRect().left + h.getBoundingClientRect().right) / 2 - vw / 2) < vw * 0.06);
    if (hb <= ir.top + 4 && centered) add("stack-hero", bigImg);
  }

  // 全页文字几乎都居中
  const blocks = all.filter((el) => vis(el) && ownText(el).length >= 4 && el.getBoundingClientRect().width > 0);
  const centeredN = blocks.filter((el) => cs(el).textAlign === "center").length;
  if (blocks.length >= 12 && centeredN / blocks.length >= 0.7) add("all-centered", document.body, `${centeredN}/${blocks.length} 段居中`);

  // 宽屏首屏内容太窄
  if (vw >= 1200) {
    let l = vw, r = 0;
    first.filter((el) => ownText(el) || isImg(el)).forEach((el) => { const b = el.getBoundingClientRect(); if (b.width < vw * 0.98) { l = Math.min(l, b.left); r = Math.max(r, b.right); } });
    if (r > l && (r - l) / vw < 0.45) add("desktop-empty", document.body, `首屏内容只占宽度 ${Math.round(((r - l) / vw) * 100)}%`);
  }

  // 卡片、圆角、渐变字、边线
  const isCard = (el) => {
    const s = cs(el), r = el.getBoundingClientRect();
    const tooSmall = r.width < 60 || r.height < 40, square = parseFloat(s.borderTopLeftRadius) < 6;
    if (tooSmall || square) return false;
    const border = !transparent(s.borderTopColor) && parseFloat(s.borderTopWidth) >= 1;
    return s.boxShadow !== "none" || border || !transparent(s.backgroundColor);
  };
  const cards = new Set(all.filter((el) => vis(el) && isCard(el)));
  cards.forEach((el) => { for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) if (cards.has(p)) { add("nested-card", el); break; } });
  const radii = new Set();
  all.forEach((el) => {
    const s = cs(el), r = el.getBoundingClientRect();
    if (!vis(el) || r.width < 40) return;
    const rad = parseFloat(s.borderTopLeftRadius);
    if (rad >= 2 && rad < Math.min(r.width, r.height) / 2 - 1 && (s.boxShadow !== "none" || !transparent(s.backgroundColor) || parseFloat(s.borderTopWidth) >= 1)) radii.add(Math.round(rad));
    const clip = s.getPropertyValue("-webkit-background-clip") || s.backgroundClip || "";
    if (clip.includes("text") && s.backgroundImage.includes("gradient") && el.innerText.trim()) add("gradient-text", el);
    const bl = parseFloat(s.borderLeftWidth), br = parseFloat(s.borderRightWidth), bt = parseFloat(s.borderTopWidth), bb = parseFloat(s.borderBottomWidth);
    const side = bl >= 2 && bl >= 2 * Math.max(br, bt, bb) ? s.borderLeftColor : br >= 2 && br >= 2 * Math.max(bl, bt, bb) ? s.borderRightColor : null;
    if (side && !transparent(side) && r.height >= 16) { const m = side.match(/[\d.]+/g).map(Number); if (Math.max(m[0], m[1], m[2]) - Math.min(m[0], m[1], m[2]) > 40) add("side-stripe", el); }
  });
  if (radii.size > 2) add("radius-mix", document.body, [...radii].sort((a, b) => a - b).join("/") + "px");

  // 眉标：标题正上方的短小字，全大写英文或字距很宽
  const titles = all.filter((el) => vis(el) && ownText(el) && parseFloat(cs(el).fontSize) >= 24);
  all.forEach((el) => {
    const t = ownText(el); if (!t || t.length > 24 || !vis(el)) return;
    const s = cs(el), fs = parseFloat(s.fontSize); if (fs > 15) return;
    const caps = /[A-Z]{3,}/.test(t) && t === t.toUpperCase() && /^[\x20-\x7E·—]+$/.test(t);
    const tracked = parseFloat(s.letterSpacing) >= fs * 0.12;
    if (!caps && !tracked) return;
    const r = el.getBoundingClientRect();
    if (titles.some((h) => { const hr = h.getBoundingClientRect(); return h !== el && hr.top - r.bottom >= -2 && hr.top - r.bottom <= 36 && Math.min(hr.right, r.right) - Math.max(hr.left, r.left) > 0; })) add("eyebrow", el);
  });

  // 表情符号当图标
  const emoji = /^(?:\p{Extended_Pictographic}\uFE0F?(?:\u200D\p{Extended_Pictographic}\uFE0F?)*)$/u;
  const em = all.filter((el) => vis(el) && emoji.test(ownText(el)));
  if (em.length >= 2) em.forEach((el) => add("emoji-icon", el));

  // 大块 SVG 插画
  document.querySelectorAll("svg").forEach((svg) => {
    const r = svg.getBoundingClientRect(); if ((r.width * r.height) / A < 0.12 || !vis(svg)) return;
    const shapes = [...svg.querySelectorAll("path,ellipse,circle,polygon")].filter((n) => { const f = cs(n).fill; return f && f !== "none" && !transparent(f); });
    const longPaths = shapes.filter((n) => n.tagName === "path" && (n.getAttribute("d") || "").length > 300).length;
    if (shapes.length >= 10 || longPaths >= 3) add("svg-drawing", svg, `${shapes.length} 个填色图形`);
  });

  // 动效
  const g = window.gsap, ST = window.ScrollTrigger;
  const cssAnim = typeof document.getAnimations === "function" ? document.getAnimations().length : 0;
  if (!g && !cssAnim) add("no-motion", document.body);
  if (g) {
    const sts = ST ? ST.getAll() : [];
    if (!sts.some((s) => s.vars && s.vars.scrub)) add("no-scroll-driven", document.body, `滚动触发 ${sts.length} 个，跟随滚动 0 个`);
    const SKIP = new Set(["duration", "ease", "delay", "stagger", "scrollTrigger", "immediateRender", "overwrite", "clearProps", "repeat", "yoyo", "paused", "id", "data", "lazy", "runBackwards", "startAt", "transformOrigin", "callbackScope", "onComplete", "onStart", "onUpdate", "onRepeat", "onReverseComplete", "onInterrupt", "parent", "inherit", "repeatDelay", "keyframes", "css"]);
    const reveal = [];
    const walk = (tl, st) => tl.getChildren(false, true, true).forEach((c) => {
      const s = st || (c.vars && c.vars.scrollTrigger);
      if (c.getChildren) walk(c, s);
      else if (s && !(typeof s === "object" && s.scrub)) {
        const keys = Object.keys(c.vars).filter((k) => !SKIP.has(k) && !/^on/.test(k)).sort();
        const sig = keys.map((k) => k + ":" + (typeof c.vars[k] === "number" ? Math.round(c.vars[k]) : String(c.vars[k]).slice(0, 12))).join(",") + "|" + String(c.vars.ease || "");
        reveal.push({ keys, sig });
      }
    });
    try { walk(g.globalTimeline, null); } catch (e) {}
    const fadeOnly = reveal.filter((r) => r.keys.length && r.keys.every((k) => /^(opacity|autoAlpha|y|yPercent)$/.test(k)));
    if (reveal.length >= 3 && fadeOnly.length === reveal.length) add("uniform-fade", document.body, `${reveal.length} 个滚动出现全是淡入上移`);
    const bySig = {}; reveal.forEach((r) => (bySig[r.sig] = (bySig[r.sig] || 0) + 1));
    Object.entries(bySig).forEach(([s, n]) => { if (n >= 4) add("repeated-reveal", document.body, `${n} 次：${s.slice(0, 40)}`); });
  }

  const EXPLAIN = new Set(["svg-drawing", "split-hero", "stack-hero", "all-centered", "radius-mix", "desktop-empty"]);
  const pack = (keys) => keys.map((k) => ({ rule: k, label: LABEL[k], count: found[k].n || found[k].length, examples: found[k] }));
  const keys = Object.keys(found);
  return { url: location.href, size: vw + "x" + vh, must: pack(keys.filter((k) => !EXPLAIN.has(k))), explain: pack(keys.filter((k) => EXPLAIN.has(k))) };
})()
