// 片子自己的河道（片子目录的 rivers.json，示意）：古今改道的河段换成当时的走向（如东汉黄河在乌巢、阳武以北），随包数据里没有的小河手画（如淝水）。
// rivers.json：{ "rivers": [ { "name": "淝水", "points": [[经度, 纬度], …] },
//                            { "name": "东汉黄河", "replace": { "name": "Huang", "east": 113.55 }, "points": [[113.75, 35.03], …] } ] }
// replace：把随包的这条河（Natural Earth 英文名）在 east 以东（或 west 以西）截掉，从截断处接上 points；不写 replace 就是新加一条河（写中文名，地图上自动标河名）。

// 加密到约 0.03 度一个点（和随包河道差不多密）：河名才落在这一段中间
export function densify(pts, step = 0.03) {
  return pts.slice(1).reduce((a, [x1, y1], i) => {
    const [x0, y0] = pts[i], n = Math.max(1, Math.round(Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0)) / step));
    for (let k = 1; k <= n; k++) a.push([+(x0 + ((x1 - x0) * k) / n).toFixed(5), +(y0 + ((y1 - y0) * k) / n).toFixed(5)]);
    return a;
  }, [pts[0]]);
}

// R：geo_extract 出来的 rivers.json（{ lines: [{ name, parts }] }）；C：片子的 rivers.json。改 R，返回用到的河名；写错了抛错
export function applyCustomRivers(R, C) {
  const names = [];
  for (const c of C.rivers || []) {
    if (!c.name || !Array.isArray(c.points) || c.points.length < 2) throw new Error('rivers.json：每条要有 name 和至少两个点 points（[经度, 纬度]）');
    const pts = densify(c.points), rp = c.replace;
    if (rp) {
      if ((rp.east == null) === (rp.west == null)) throw new Error(`rivers.json：${c.name} 的 replace 写 east（截掉以东）或 west（截掉以西）其中一个`);
      const beyond = q => (rp.east != null ? q[0] > rp.east : q[0] < rp.west);   // 同名的河可能有好几段，挑真正跨过截断处的那一段
      const f = R.lines.find(x => x.name === rp.name && x.parts.some(part => part.some(beyond)));
      if (!f) throw new Error(`rivers.json：${c.name} 要替换的河 ${rp.name} 不在这片地图里，或者没有跨过截断经度`);
      const keep = q => !beyond(q);
      f.parts = f.parts.map(part => (rp.east != null) === (part[0][0] <= part[part.length - 1][0]) ? part : [...part].reverse())   // 截断那头朝着新河道
        .map(part => part.filter(keep)).filter(part => part.length >= 2);
      const host = [...f.parts].sort((a, b) => b.length - a.length)[0];
      if (host) host.push(...pts); else f.parts.push(pts);
    } else R.lines.push({ name: c.name, parts: [pts] });
    names.push(c.name);
  }
  return names;
}
