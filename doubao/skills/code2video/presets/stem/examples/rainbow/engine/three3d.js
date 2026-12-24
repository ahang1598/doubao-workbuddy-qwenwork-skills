// 3D 图层（three.js r182，engine/vendor/three.min.js，MIT）：剧本里 "type": "three" 的幕由这里画。
// 做法：three.js 在一张离屏 WebGL 画布上渲染，再整张画进 core.js 的 2D 画布；标注、字幕照旧用 2D 的 txt 写在上面，质检照常登记。
// 无头浏览器要开软件模拟显卡（cdp.mjs 的 webgl 选项，render、qa 看到片子里有 3D 会自动打开）。画面只由时间 t 决定，雨滴用固定种子。
// 坐标：y 朝上，地面是 y = 0；太阳方位 az = 0 时太阳在 +z 一侧（人背对太阳、面朝 -z），elev 是太阳离地平线的高度（度）。
'use strict';
const THREE3D = (() => {
  if (typeof THREE === 'undefined') return null;
  let R = null, GLC = null, FAIL = null;
  const THUMB = makeCanvas(64, 36);
  const built = new Map();
  const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
  const UP = V(0, 1, 0), RAD = Math.PI / 180;
  const NAMED = { red: '#E8574B', blue: '#4FA3E8', green: '#5BBF7A', purple: '#9C7BE0', gold: '#E2BE6A', teal: '#5FD1C6', white: '#F4F1EA', gray: '#8C93A3' };
  // 3D 画面上的字：天空、地面都偏暗，不管哪种主题都用浅色字加深色描边（浅色主题原来用深色字，压在傍晚天空上看不清）
  const T3_INK = '#F4F1EA', T3_DIM = '#CFCBC0';
  const colorOf = (c, d) => new THREE.Color(NAMED[c] || c || d);
  // 光谱：彩虹带、亮起来的雨滴按角度上色（内圈紫、外圈红）
  const SPEC = ['#7A3CFF', '#3D5BFF', '#2FA8FF', '#3FD06A', '#F4E04D', '#FF9A2E', '#FF3B30'].map(c => new THREE.Color(c));
  function spectrum(u, out = new THREE.Color()) {
    const x = clamp(u) * (SPEC.length - 1), k = Math.min(SPEC.length - 2, Math.floor(x));
    return out.copy(SPEC[k]).lerp(SPEC[k + 1], x - k);
  }
  const SKY = {
    dusk: { top: '#1D2B47', hor: '#7F8DA6', ground: '#46603F' },     // 雨后傍晚，背向太阳那一侧的天
    day: { top: '#2F6DB5', hor: '#A9C6E6', ground: '#3C5A35' },
    space: { top: '#03050B', hor: '#070B16', ground: '#101418', stars: true },
  };

  function renderer() {
    if (R || FAIL) return R;
    try {
      GLC = makeCanvas(W, H);
      R = new THREE.WebGLRenderer({ canvas: GLC, antialias: true, preserveDrawingBuffer: true });
      R.setPixelRatio(1); R.setSize(W, H, false); R.localClippingEnabled = true;
    } catch (e) { FAIL = e; }
    return R;
  }
  function softDot(size = 64) { // 雨滴、太阳用的圆形光点贴图
    const c = makeCanvas(size, size), g = c.getContext('2d'), gr = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
    gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.35, 'rgba(255,255,255,0.75)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = gr; g.fillRect(0, 0, size, size);
    const tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; return tx;
  }
  // 一根有粗细的线段（WebGL 的线只有 1 像素宽，所以用细圆柱）
  function tube(a, b, r, mat) {
    const d = b.clone().sub(a), len = d.length(), m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, 1, 8, 1, true), mat);
    m.scale.set(1, Math.max(len, 1e-6), 1); m.position.copy(a).addScaledVector(d, 0.5);
    if (len > 1e-9) m.quaternion.setFromUnitVectors(UP, d.normalize());
    return m;
  }
  // 以 axis 为 z 轴、朝上的那个垂直方向为 y 轴的坐标架（光锥、彩虹带、角度弧都在这个架子里造）
  function frameOf(axis) {
    const z = axis.clone().normalize();
    let y = UP.clone().addScaledVector(z, -UP.dot(z));
    if (y.lengthSq() < 1e-8) y = V(0, 0, -1).addScaledVector(z, z.z);
    y.normalize();
    const x = V().crossVectors(y, z).normalize();
    return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z));
  }
  const dashed = (len, r, mat, dash = 1.2, gap = 0.8) => { // 沿 +z 的虚线
    const g = new THREE.Group();
    for (let s = 0; s < len; s += dash + gap) g.add(tube(V(0, 0, s), V(0, 0, Math.min(len, s + dash)), r, mat));
    return g;
  };

  function build(spec) {
    const sc = new THREE.Scene(), cam = new THREE.PerspectiveCamera(55, W / H, 0.05, 4000);
    const sky = { ...(SKY[spec.sky?.preset] || SKY.dusk), ...(spec.sky?.top ? { top: spec.sky.top } : {}), ...(spec.sky?.hor ? { hor: spec.sky.hor } : {}) };
    // 天空：一个从里面看的大球，按高度从地平线色过渡到天顶色
    const sg = new THREE.SphereGeometry(2000, 48, 24), top = colorOf(sky.top), hor = colorOf(sky.hor), cols = [];
    const pos = sg.getAttribute('position');
    for (let i = 0; i < pos.count; i++) { const k = Math.pow(clamp(pos.getY(i) / 2000), 0.55); const c = hor.clone().lerp(top, k); cols.push(c.r, c.g, c.b); }
    sg.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3));
    sc.add(new THREE.Mesh(sg, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide, depthWrite: false, fog: false })));
    if (sky.stars) {
      const r = rng(11), n = 2500, sp = [];
      for (let i = 0; i < n; i++) { const u = r() * 2 - 1, ph = r() * Math.PI * 2, s = Math.sqrt(1 - u * u); sp.push(1800 * s * Math.cos(ph), 1800 * u, 1800 * s * Math.sin(ph)); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(sp, 3));
      sc.add(new THREE.Points(g, new THREE.PointsMaterial({ color: 0xffffff, size: 1.6, sizeAttenuation: false, fog: false })));
    }
    if (spec.ground) {
      const g = new THREE.Mesh(new THREE.CircleGeometry(1500, 96), new THREE.MeshLambertMaterial({ color: colorOf(spec.ground.color, sky.ground), transparent: spec.ground.opacity < 1, opacity: spec.ground.opacity ?? 1 }));
      g.rotation.x = -Math.PI / 2; sc.add(g);
      sc.fog = new THREE.Fog(hor, spec.fog?.[0] ?? 260, spec.fog?.[1] ?? 1400);
    }
    sc.add(new THREE.AmbientLight(0xffffff, sky.stars ? 0.12 : 1.15));   // 太空里背光那面要暗（月相、地球昼夜），地面场景要亮
    const sunL = new THREE.DirectionalLight(0xfff1d6, sky.stars ? 2.6 : 1.4); sc.add(sunL); sc.add(sunL.target);
    const dot = softDot();
    const sunSpr = new THREE.Sprite(new THREE.SpriteMaterial({ map: dot, color: 0xffe6a8, transparent: true, depthWrite: false, fog: false, blending: THREE.AdditiveBlending }));
    sunSpr.scale.set(160, 160, 1); sc.add(sunSpr);

    const S = { sc, cam, sky, sunL, sunSpr, objs: [], labels: [], persons: {}, dot, sun: V(0, 0.3, 1).normalize(), u: 0 };
    // 人：脚站在 at，眼睛在 at 上方 1.6（点名就是人的名字）
    for (const o of spec.objs) if (o.kind === 'person') {
      const g = new THREE.Group(), mat = new THREE.MeshLambertMaterial({ color: colorOf(o.color, '#1E2026'), transparent: true }), h = o.height ?? 1.7;
      const body = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.24, h * 0.5, 16), mat); body.position.y = h * 0.62; g.add(body);
      const head = new THREE.Mesh(new THREE.SphereGeometry(h * 0.1, 20, 12), mat); head.position.y = h * 0.94; g.add(head);
      for (const s of [-1, 1]) { const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, h * 0.4, 8), mat); leg.position.set(s * 0.1, h * 0.2, 0); g.add(leg); }
      g.position.set(...o.at); sc.add(g);
      S.persons[o.name] = V(o.at[0], o.at[1] + h * 0.94, o.at[2]);
      S.objs.push({ o, mats: [[mat, 1]], node: g, anchor: () => S.persons[o.name].clone().add(V(0, 0.45, 0)) });
    }
    const P = ref => { // 点：[x, y, z]、点名、人名、{ from, dir, len }（从某点沿某方向走多远），或动点 { path }（按这一幕的 u 插值）
      if (Array.isArray(ref)) return V(...ref);
      if (ref && ref.path) { const n = ref.path.length - 1, x = clamp(S.u) * n, k = Math.min(n - 1, Math.floor(x)), f = x - k, a = ref.path[k], b = ref.path[k + 1]; return V(lerp(a[0], b[0], f), lerp(a[1], b[1], f), lerp(a[2], b[2], f)); }
      if (typeof ref === 'string') { if (S.persons[ref]) return S.persons[ref].clone(); if (spec.pts[ref]) return P(spec.pts[ref]); return V(); }
      if (ref && ref.from !== undefined) return P(ref.from).addScaledVector(D(ref.dir), ref.len);
      return V();
    };
    const D = d => (d === 'sun' ? S.sun.clone() : d === 'antisun' ? S.sun.clone().negate() : V(...d).normalize());
    S.P = P; S.D = D;

    for (const o of spec.objs) {
      const base = o.opacity ?? 1, add = { blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, fog: false };
      const clip = o.clip === 'ground' ? [new THREE.Plane(V(0, 1, 0), 0)] : [];
      if (o.kind === 'rays') { // 平行的太阳光：几支从太阳那边照过来的短箭头，箭头停在 around 附近（太长的光束会擦过镜头，被透视拉成大扇面）
        const mat = new THREE.MeshBasicMaterial({ color: colorOf(o.color, '#FFE7A8'), transparent: true, depthWrite: false }), g = new THREE.Group();
        const n = o.n, sp = o.spread ?? 1.2, L = o.len ?? 5, r = o.width ?? 0.035;
        for (let k = 0; k < n; k++) {
          const x = n > 1 ? (k - (n - 1) / 2) * sp * 2 / (n - 1) : 0, y = (k % 2 ? 0.35 : -0.35) * sp;
          g.add(tube(V(x, y, 1.2 + L), V(x, y, 1.6), r, mat));
          const head = new THREE.Mesh(new THREE.ConeGeometry(r * 4, r * 12, 12), mat); head.position.set(x, y, 1.6); head.quaternion.setFromUnitVectors(UP, V(0, 0, -1)); g.add(head);
        }
        sc.add(g);
        S.objs.push({ o, mats: [[mat, base * 0.8]], node: g, update: () => { g.position.copy(P(o.around)).add(V(0, 0.4, 0)); g.quaternion.copy(frameOf(S.sun)); } });
      } else if (o.kind === 'axis') { // 从某点沿某方向的一条虚线（背向太阳的那条线）
        const mat = new THREE.MeshBasicMaterial({ color: colorOf(o.color, '#F4F1EA'), transparent: true, depthWrite: false, clippingPlanes: clip });
        const g = o.dash === false ? tube(V(), V(0, 0, o.len), o.width ?? 0.08, mat) : dashed(o.len, o.width ?? 0.08, mat, o.len / 40, o.len / 60);
        const holder = new THREE.Group(); holder.add(g); sc.add(holder);
        S.objs.push({ o, mats: [[mat, base]], node: holder, grow: g, update: () => { holder.position.copy(P(o.from)); holder.quaternion.copy(frameOf(D(o.dir))); },
          anchor: () => P(o.from).addScaledVector(D(o.dir), o.len) });
      } else if (o.kind === 'cone' || o.kind === 'bow') {
        // 光锥：从 apex 沿 axis 张开 angle 度、长 len 的圆锥面；彩虹带：同一个圆锥上，从 inner 到 outer 度、离 apex dist 远的一圈色带
        const g = new THREE.BufferGeometry(), segs = 160, ps = [], cs = [], idx = [];
        const rows = o.kind === 'cone' ? 12 : 10;
        for (let j = 0; j <= rows; j++) {
          const u = j / rows, th = (o.kind === 'cone' ? o.angle : lerp(o.inner, o.outer, u)) * RAD, d = o.kind === 'cone' ? u * o.len : o.dist;
          const c = o.kind === 'bow' ? spectrum(u) : colorOf(o.color, '#E2BE6A');
          for (let k = 0; k <= segs; k++) { const ph = (k / segs) * Math.PI * 2; ps.push(d * Math.sin(th) * Math.sin(ph), d * Math.sin(th) * Math.cos(ph), d * Math.cos(th)); cs.push(c.r, c.g, c.b); }
        }
        for (let j = 0; j < rows; j++) for (let k = 0; k < segs; k++) { const a = j * (segs + 1) + k, b = a + segs + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); }
        g.setAttribute('position', new THREE.Float32BufferAttribute(ps, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(cs, 3)); g.setIndex(idx);
        const holder = new THREE.Group(), mats = [];
        // 光锥的面用叠加发光、很淡（形状靠母线）；彩虹带用普通混合，颜色不会叠成白色
        const mat = o.kind === 'cone' ? new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide, clippingPlanes: clip, ...add })
          : new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide, clippingPlanes: clip, transparent: true, depthWrite: false, fog: false });
        holder.add(new THREE.Mesh(g, mat)); mats.push([mat, base * (o.kind === 'cone' ? 0.07 : 0.9)]);
        if (o.kind === 'bow' && o.halo !== false) { // 彩虹带外面再叠一圈更宽、很淡的发光，看着更亮、更像真的
          const hg = new THREE.BufferGeometry(), hp = [], hc = [], hi = [], R2 = 6;
          for (let j = 0; j <= R2; j++) {
            const u = j / R2, th2 = lerp(o.inner - 0.9, o.outer + 0.9, u) * RAD, c = spectrum(clamp((u * (o.outer - o.inner + 1.8) - 0.9) / (o.outer - o.inner))), fall = Math.sin(Math.PI * u);
            for (let k = 0; k <= segs; k++) { const ph = (k / segs) * Math.PI * 2; hp.push(o.dist * Math.sin(th2) * Math.sin(ph), o.dist * Math.sin(th2) * Math.cos(ph), o.dist * Math.cos(th2)); hc.push(c.r * fall, c.g * fall, c.b * fall); }
          }
          for (let j = 0; j < R2; j++) for (let k = 0; k < segs; k++) { const a2 = j * (segs + 1) + k, b2 = a2 + segs + 1; hi.push(a2, b2, a2 + 1, b2, b2 + 1, a2 + 1); }
          hg.setAttribute('position', new THREE.Float32BufferAttribute(hp, 3)); hg.setAttribute('color', new THREE.Float32BufferAttribute(hc, 3)); hg.setIndex(hi);
          const hm = new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide, clippingPlanes: clip, ...add });
          holder.add(new THREE.Mesh(hg, hm)); mats.push([hm, base * 0.35]);
        }
        let ghostM = null;
        if (o.ghost) { // 地面以下被挡住的那部分：只画地下这一截，淡淡地透过地面
          ghostM = new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide, transparent: true, depthWrite: false, depthTest: false, fog: false, clippingPlanes: [new THREE.Plane(V(0, -1, 0), 0)] });
          holder.add(new THREE.Mesh(g, ghostM));
        }
        if (o.kind === 'cone') { // 母线和口沿，让圆锥的形状看得出来
          const lm = new THREE.MeshBasicMaterial({ color: colorOf(o.color, '#E2BE6A'), transparent: true, depthWrite: false, clippingPlanes: clip });
          const r = o.width ?? o.len / 400, th = o.angle * RAD, rim = [];
          for (let k = 0; k < 12; k++) { const ph = (k / 12) * Math.PI * 2; holder.add(tube(V(), V(o.len * Math.sin(th) * Math.sin(ph), o.len * Math.sin(th) * Math.cos(ph), o.len * Math.cos(th)), r, lm)); }
          for (let k = 0; k <= 96; k++) { const ph = (k / 96) * Math.PI * 2; rim.push(V(o.len * Math.sin(th) * Math.sin(ph), o.len * Math.sin(th) * Math.cos(ph), o.len * Math.cos(th))); }
          for (let k = 0; k < 96; k++) holder.add(tube(rim[k], rim[k + 1], r, lm));
          mats.push([lm, base * 0.6]);
        }
        sc.add(holder);
        const th = (o.kind === 'cone' ? o.angle : o.outer) * RAD, d = o.kind === 'cone' ? o.len : o.dist;
        S.objs.push({ o, mats, node: holder, update: (t, a) => {
          holder.position.copy(P(o.apex)); holder.quaternion.copy(frameOf(D(o.axis)));
          if (ghostM) ghostM.opacity = o.ghost * a * (o.ghostUntil ? 1 - sm(ramp(t, o.ghostUntil, o.ghostUntil + 0.8)) : 1);
        },
          anchor: () => holder.localToWorld(V(0, d * Math.sin(th), d * Math.cos(th))) });
      } else if (o.kind === 'rain') { // 雨滴：盒子里随机撒（固定种子）；写了 glow 的，落在那圈角度上的雨滴按光谱亮起来
        const r = rng(o.seed ?? 7), [x0, x1, y0, y1, z0, z1] = o.box, ps = new Float32Array(o.n * 3), cs = new Float32Array(o.n * 3);
        for (let i = 0; i < o.n; i++) { ps[i * 3] = lerp(x0, x1, r()); ps[i * 3 + 1] = lerp(y0, y1, r()); ps[i * 3 + 2] = lerp(z0, z1, r()); }
        const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(ps, 3)); g.setAttribute('color', new THREE.BufferAttribute(cs, 3));
        const mat = new THREE.PointsMaterial({ size: o.size ?? 0.35, map: dot, vertexColors: true, ...add });
        const pts = new THREE.Points(g, mat); sc.add(pts);
        const dim = o.dim ?? 0.035, c = new THREE.Color(), tint = (o.glow || []).map(gl => gl.color ? colorOf(gl.color) : null);
        S.objs.push({ o, mats: [[mat, base]], node: pts, update: () => {
          const gls = (o.glow || []).map(gl => ({ ...gl, ap: P(gl.apex), ax: D(gl.axis) }));
          for (let i = 0; i < o.n; i++) {
            let best = -1, which = -1;
            for (let k = 0; k < gls.length; k++) {
              const gl = gls[k], dx = ps[i * 3] - gl.ap.x, dy = ps[i * 3 + 1] - gl.ap.y, dz = ps[i * 3 + 2] - gl.ap.z, L = Math.hypot(dx, dy, dz) || 1;
              const ang = Math.acos(clamp((dx * gl.ax.x + dy * gl.ax.y + dz * gl.ax.z) / L, -1, 1)) / RAD, u = (ang - gl.inner) / (gl.outer - gl.inner);
              if (u >= -0.15 && u <= 1.15) { best = u; which = k; }
            }
            if (which >= 0 && gls[which].a > 0.003) {
              const lit = gls[which].a * (1 - Math.max(0, Math.abs(best - 0.5) - 0.5) / 0.15);
              if (tint[which]) c.copy(tint[which]); else spectrum(best, c);
              cs[i * 3] = lerp(dim, c.r * 1.6, lit); cs[i * 3 + 1] = lerp(dim, c.g * 1.6, lit); cs[i * 3 + 2] = lerp(dim, c.b * 1.6, lit);
            } else cs[i * 3] = cs[i * 3 + 1] = cs[i * 3 + 2] = dim;
          }
          g.getAttribute('color').needsUpdate = true;
        } });
      } else if (o.kind === 'sphere') {
        const mat = new THREE.MeshPhongMaterial({ color: colorOf(o.color, '#9FD3FF'), transparent: true, shininess: 12, specular: 0x222222 });   // 高光弱一点：球（月亮、地球）上不要刺眼的白点
        const m = new THREE.Mesh(new THREE.SphereGeometry(o.r, 48, 24), mat); sc.add(m);
        S.objs.push({ o, mats: [[mat, base]], node: m, update: () => m.position.copy(P(o.at)), anchor: () => P(o.at).add(V(0, o.r * 1.2, 0)) });
      } else if (o.kind === 'line3') { // 折线：依次连 points 里的点；写了 draw 时按字幕一段段画出来
        const mat = new THREE.MeshBasicMaterial({ color: colorOf(o.color, '#F4F1EA'), transparent: true, depthWrite: false, clippingPlanes: clip });
        const g = new THREE.Group(); sc.add(g);
        S.objs.push({ o, mats: [[mat, base]], node: g, update: (t) => {
          for (const c of g.children) c.geometry.dispose();   // 每帧重造，旧的要释放，不然几千帧下来显存会涨
          g.clear();
          const ps = o.points.map(P), lens = ps.slice(1).map((p, k) => p.distanceTo(ps[k])), total = lens.reduce((x, y) => x + y, 0);
          let left = total * (o.draw ? eio(ramp(t, o.draw[0], o.draw[1])) : 1);
          for (let k = 0; k < lens.length && left > 1e-6; k++) { const f = Math.min(1, left / (lens[k] || 1)); g.add(tube(ps[k], ps[k].clone().lerp(ps[k + 1], f), o.width ?? 0.08, mat)); left -= lens[k]; }
        }, anchor: () => P(o.points[o.points.length - 1]) });
      } else if (o.kind === 'arc') { // 角度弧：在 at 点，从 axis 方向朝上转 angle 度
        const mat = new THREE.MeshBasicMaterial({ color: colorOf(o.color, '#F4F1EA'), transparent: true, depthWrite: false, depthTest: false });
        const g = new THREE.Group(), n = 40, rr = o.r, th = o.angle * RAD;
        for (let k = 0; k < n; k++) g.add(tube(V(0, rr * Math.sin(th * k / n), rr * Math.cos(th * k / n)), V(0, rr * Math.sin(th * (k + 1) / n), rr * Math.cos(th * (k + 1) / n)), o.width ?? rr / 120, mat));
        sc.add(g);
        S.objs.push({ o, mats: [[mat, base]], node: g, update: () => { g.position.copy(P(o.at)); g.quaternion.copy(frameOf(D(o.axis))); },
          anchor: () => g.localToWorld(V(0, rr * 1.12 * Math.sin(th / 2), rr * 1.12 * Math.cos(th / 2))) });
      } else if (o.kind === 'orbit') { // 一圈细线（轨道）：圆心 center，所在平面的法线 normal，半径 r
        const mat = new THREE.MeshBasicMaterial({ color: colorOf(o.color, '#8C93A3'), transparent: true, depthWrite: false }), g = new THREE.Group(), n = 120, rim = [];
        for (let k = 0; k <= n; k++) { const ph = (k / n) * Math.PI * 2; rim.push(V(o.r * Math.cos(ph), o.r * Math.sin(ph), 0)); }
        for (let k = 0; k < n; k++) g.add(tube(rim[k], rim[k + 1], o.width ?? o.r / 250, mat));
        sc.add(g);
        S.objs.push({ o, mats: [[mat, base * 0.7]], node: g, update: () => { g.position.copy(P(o.center)); g.quaternion.setFromUnitVectors(V(0, 0, 1), D(o.normal)); }, anchor: () => P(o.center).add(V(0, o.r, 0)) });
      } else if (o.kind === 'mark') { // 一个发光的点（对日点、影子的位置）
        const mat = new THREE.SpriteMaterial({ map: dot, color: colorOf(o.color, '#F4F1EA'), ...add, depthTest: false });
        const m = new THREE.Sprite(mat); sc.add(m);
        S.objs.push({ o, mats: [[mat, base]], node: m, update: () => { const p = P(o.at); m.position.copy(p); const s = (o.size ?? 0.04) * cam.position.distanceTo(p); m.scale.set(s, s, 1); }, anchor: () => P(o.at) });
      } else if (o.kind === 'text') {
        S.objs.push({ o, mats: [], node: null, anchor: () => P(o.at) });
      }
    }
    return S;
  }

  // 关键帧：[{ t0, t1, ...值 }]，第一帧是起点；到 t0 开始变、t1 变到位
  function keyed3(keys, t, pick) {
    let cur = pick(keys[0]);
    for (let k = 1; k < keys.length; k++) { const u = eio(ramp(t, keys[k].t0, keys[k].t1)); if (u <= 0) break; cur = pick(keys[k], cur, u); }
    return cur;
  }
  function draw(spec, t, A, s) {
    if (!renderer()) throw new Error(`第 ${s.i + 1} 幕（three）：3D 画面建不起来（${FAIL && FAIL.message}）。浏览器要开软件模拟显卡：用 make.mjs 出片会自动打开；自己写的脚本要给 cdp.mjs 的 launch 传 webgl: true`);
    let S = built.get(s.id);
    if (!S) { S = build(spec); built.set(s.id, S); }
    S.u = spec.move ? ({ in: v => v * v, out: eo, linear: v => v }[spec.move.ease] || eio)(ramp(t, spec.move.t0, spec.move.t1)) : 0;   // 动点：u 在 move 那几句字幕里从 0 走到 1
    // 太阳
    const sun = keyed3(spec.sun, t, (k, prev, u) => (prev ? { elev: lerp(prev.elev, k.elev, u), az: lerp(prev.az, k.az, u) } : { elev: k.elev, az: k.az }));
    S.sun.set(Math.sin(sun.az * RAD) * Math.cos(sun.elev * RAD), Math.sin(sun.elev * RAD), Math.cos(sun.az * RAD) * Math.cos(sun.elev * RAD)).normalize();
    S.sunL.position.copy(S.sun).multiplyScalar(100); S.sunSpr.position.copy(S.sun).multiplyScalar(1500);
    // 镜头
    const cam = keyed3(spec.cam, t, (k, prev, u) => {
      const v = { pos: S.P(k.pos), look: S.P(k.look), fov: k.fov };
      return prev ? { pos: prev.pos.clone().lerp(v.pos, u), look: prev.look.clone().lerp(v.look, u), fov: lerp(prev.fov, v.fov, u) } : v;
    });
    S.cam.position.copy(cam.pos); S.cam.fov = cam.fov; S.cam.updateProjectionMatrix(); S.cam.lookAt(cam.look); S.cam.updateMatrixWorld();
    // 物体：显隐、透明度、跟着太阳转的方向
    for (const ob of S.objs) {
      const o = ob.o, a = env(t, o.t, o.until ?? 1e9, 0.6, 0.6);
      if (o.kind === 'rain') for (const gl of (o.glow || [])) gl.a = env(t, gl.t ?? o.t, gl.until ?? 1e9, 0.9, 0.6);
      if (ob.node) ob.node.visible = a > 0.003;
      for (const [m, b] of ob.mats) m.opacity = b * a;
      if (a > 0.003 && ob.update) ob.update(t, a);
      if (ob.grow) ob.grow.scale.z = o.draw ? Math.max(1e-3, eio(ramp(t, o.draw[0], o.draw[1]))) : 1;
      ob.a = a;
    }
    if (window.CUSTOM3D && spec.custom3d) {
      const f = window.CUSTOM3D[spec.custom3d];
      if (!f) throw new Error(`第 ${s.i + 1} 幕要的 3D 自定义画面 ${spec.custom3d} 在 custom.js 的 window.CUSTOM3D 里没有定义`);
      f(t, s, { THREE, scene: S.sc, camera: S.cam, P: S.P, D: S.D });
    }
    R.render(S.sc, S.cam);
    ctx.save(); ctx.globalAlpha = A; ctx.drawImage(GLC, 0, 0, W, H); ctx.restore();
    // 3D 画面算“有画面”。按实际明暗分成 8×4 块登记：字压在亮的那几块上，质检会要求描边或衬底
    const th = THUMB.getContext('2d', { willReadFrequently: true }); th.drawImage(GLC, 0, 0, 64, 36);
    let maxLum = 0;
    const px = th.getImageData(0, 0, 64, 36).data, lin = v => { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    for (let gy = 0; gy < 4; gy++) for (let gx = 0; gx < 8; gx++) {
      let sum = 0;
      for (let y = gy * 9; y < gy * 9 + 9; y++) for (let x = gx * 8; x < gx * 8 + 8; x++) { const i = (y * 64 + x) * 4; sum += 0.2126 * lin(px[i]) + 0.7152 * lin(px[i + 1]) + 0.0722 * lin(px[i + 2]); }
      shape('viz', gx * W / 8, gy * H / 4, W / 8, H / 4, +(sum / 72).toFixed(3), A);
      maxLum = Math.max(maxLum, sum / 72);
    }
    if (maxLum < 0.004) shape('dark3d', 0, 0, W, H, 0, A);   // 整个 3D 画面几乎全黑：镜头对着空处，或者渲染出错（three.js 出错时不报错，只出黑屏）
    // 标注：3D 里的锚点投到画面上，用 2D 的字写（质检能看到重叠、出界）
    for (const ob of S.objs) {
      const o = ob.o, text = o.kind === 'text' ? o.text : o.label;
      if (!text || !ob.anchor || ob.a <= 0.003) continue;
      const la = A * ob.a * (o.labelLine ? env(t, o.labelT, o.until ?? 1e9, 0.5, 0.5) : 1);
      if (la <= 0.003) continue;
      const p = ob.anchor().project(S.cam);
      if (p.z > 1 || Math.abs(p.x) > 1.05 || Math.abs(p.y) > 1.05) continue;
      let x = (p.x + 1) / 2 * W, y = (1 - p.y) / 2 * H;
      const pos = o.pos || 'above', f = { size: o.size ?? 36, fam: FONT.sans, wt: 600 };
      const w = advance(text, f);
      if (pos === 'above') { x -= w / 2; y -= 22; } else if (pos === 'below') { x -= w / 2; y += 50; } else if (pos === 'left') { x -= w + 22; y += 12; } else { x += 22; y += 12; }
      x = clamp(x, LAYOUT.safe.x0, LAYOUT.safe.x1 - w); y = clamp(y, LAYOUT.safe.y0 + 40, LAYOUT.subY - 140);
      txt(text, x, y, { ...f, color: o.color && o.kind === 'text' ? NAMED[o.color] || o.color : T3_INK, a: la, halo: 'rgba(6,10,24,0.85)', haloW: 8, role: 'label' });
    }
    if (spec.note) { const f = { size: 28 }; txt(spec.note, LAYOUT.safe.x1 - advance(spec.note, f), LAYOUT.subY - 150, { ...f, color: T3_DIM, a: A * 0.9, halo: 'rgba(6,10,24,0.8)', haloW: 6, role: 'label' }); }
  }
  return { draw };
})();
function vizThree(spec, t, A, s) {
  if (!THREE3D) throw new Error('没有载入 three.js：片子目录的 engine/vendor/three.min.js 缺了，跑 node $S/tools/new.mjs $F --engine 同步引擎');
  THREE3D.draw(spec, t, A, s);
}
