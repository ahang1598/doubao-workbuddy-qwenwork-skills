// 比较几个首屏布局签名（layout.js 的 grid 输出），两两算不同格子的比例。
// 用法：node scripts/griddiff.mjs "<签名A>" "<签名B>" "<签名C>"
// 通过：任意两个方向不同格子 ≥ 40%。
const sigs = process.argv.slice(2).map((s) => s.replace(/\//g, ""));
if (sigs.length < 2) { console.log("至少给两个签名"); process.exit(2); }
const cls = (k) => (k === "H" || k === "t" ? "T" : k);
let pass = true;
for (let i = 0; i < sigs.length; i++)
  for (let j = i + 1; j < sigs.length; j++) {
    const a = sigs[i], b = sigs[j], n = Math.max(a.length, b.length);
    let d = 0;
    for (let k = 0; k < n; k++) if (cls(a[k] || ".") !== cls(b[k] || ".")) d++;
    const r = d / n, ok = r >= 0.4;
    if (!ok) pass = false;
    console.log(`方向${i + 1} vs 方向${j + 1}：${Math.round(r * 100)}% 不同 ${ok ? "通过" : "太像，换一种首屏结构"}`);
  }
console.log(pass ? "PASS" : "FAIL");
process.exit(pass ? 0 : 1);
