// 画面上的普通文字里不该有公式记号：只有 tex 字段、几何里角的标注和简单点名按公式排，
// 别处写的 ^\circ、\alpha、x^2、v_0 会原样露在画面上（10-22 泛化测试 Ge3B 露出“7.2^\circ”）。
// check（story.mjs）在写剧本时查，质检（qa.mjs）出片前再查一遍画面上真画出来的字（自定义画面也算）。

const MARK = /\\[A-Za-z]+|[\^_]\{|\^\\|[A-Za-z0-9)\]]\^[-+]?[A-Za-z0-9(]|[A-Za-z]_[A-Za-z0-9]/;

// 露出来的那一段记号；没有就返回 null。网址、DOI 里的下划线不算
export function texMark(s) {
  const m = String(s ?? '').replace(/(?:https?:\/\/|doi:|\b10\.\d{4,}\/)\S+/gi, ' ').match(MARK);
  return m ? m[0] : null;
}

// 几何里按公式排的标注（和 engine/geo.js 的判断一致）：角的标注整段只由这些字符组成；点名是字母开头的简单名字
export const ANGLE_TEX = /^[\\a-zA-Z0-9{}^_′ .]+$/;
export const POINT_TEX = /^[A-Za-z][A-Za-z0-9_]*['′]*$/;

export const TEX_FIX = '度数直接写“°”，平方写“²”，下标写“v₀”，希腊字母直接打（α、θ），整条公式放进 tex';
