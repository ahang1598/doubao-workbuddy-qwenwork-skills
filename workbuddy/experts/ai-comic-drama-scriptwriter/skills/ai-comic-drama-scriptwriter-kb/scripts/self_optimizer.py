#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""智能质量评估与自动优化提示词生成器（专家自进化引擎）。口径 2026-09。
当判断输出质量未达最优时，生成本专家下一轮的优化提示词，并给出升级建议。"""
import argparse, json

DIM_RULES = {
    "官方合规": ("structure", "结构 / 字段 / en+zh 一致性 / 标识 / 署名", "补齐 plugin 字段与 AIGC 标识；跑打包断言"),
    "需求契合": ("fit", "十维画布 / 天花板能力 / 人设聚焦", "重写十维画布；收敛天花板能力到 1-3 个"),
    "领域深度": ("depth", "知识库容量 / 时效 / 洞察", "扩知识库深水区组；更新时效口径；补真实数据与信源"),
    "天花板性": ("ceiling", "能力宣言 / 碾压点 / 不可替代性", "新增 1 个差异化能力；重写能力宣言对标基准"),
    "可执行性": ("exec", "系统提示词可直接运行 / 无歧义 / 兜底", "补输出模板、异常降级、边界与拒绝清单"),
    "交付完整": ("delivery", "文件齐备 / README / 说明 / 路径", "补 README 与开发说明；校验包内路径全 ASCII"),
}
UPGRADE_PLAYBOOK = [
    "扩容知识库：按新维度切 3-4 个深水区组（每组 8-10 篇），保持编号连续",
    "加引擎：为每 2 篇文献配 1 个确定性工具，纯标准库",
    "联网升级：扩展路数与信源白名单，加并发与缓存",
    "提示词升级：能力数与工作流阶段数各上调；正文长度门槛同步上调（扩内容不降门槛）",
    "断言扩容：新增分组编号齐备性 / 新脚本齐备 / 多路矩阵 / changelog 历史保留",
]


def main():
    p = argparse.ArgumentParser(description="智能质量评估与自动优化提示词生成")
    p.add_argument("--scores", help="六维得分，逗号分隔（顺序：合规15,契合20,深度20,天花板20,可执行15,交付10）")
    p.add_argument("--total", type=float, help="总分（可替代 --scores）")
    p.add_argument("--weak", help="最弱维度名，逗号分隔（可选）")
    p.add_argument("--out", help="输出优化提示词 Markdown 路径")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    caps = [15, 20, 20, 20, 15, 10]
    names = list(DIM_RULES)
    rows = []
    if a.scores:
        try:
            sc = [float(x) for x in a.scores.split(",")]
        except ValueError:
            print("scores 格式错误"); return
        if len(sc) != 6:
            print("scores 需要 6 个数值"); return
        total = round(sum(min(c, max(0, s)) for c, s in zip(caps, sc)), 1)
        for n, s, c in zip(names, sc, caps):
            rows.append({"dim": n, "score": s, "cap": c, "ratio": round(s / c * 100, 1)})
    else:
        total = a.total if a.total is not None else 0.0
    weak = [x.strip() for x in a.weak.split(",")] if a.weak else [r["dim"] for r in rows if r["ratio"] < 85] or list(DIM_RULES)
    prompts = []
    for w in weak:
        rule = DIM_RULES.get(w)
        if rule:
            prompts.append({"dimension": w, "signal": rule[1], "action": rule[2]})
    verdict = "已达天花板（>=95），无需优化" if total >= 95 else "未达天花板（<95），建议执行下列优化"
    guidance = {
        "判断": "若总体价值或输出质量未达最优，即触发本引擎生成优化提示词",
        "触发条件": ["六维总分 < 95", "某维度得分率 < 85%", "用户反馈质量不是最优"],
        "输出": "针对最弱维度的定向优化提示词 + 五轮升级playbook",
    }
    out = {"total": total, "verdict": verdict, "dimensions": rows,
           "optimization_prompts": prompts, "playbook": UPGRADE_PLAYBOOK, "guidance": guidance}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    md = [f"# 专家自进化优化提示词（{verdict}）", "", f"- 当前总分：{total} / 100", ""]
    if rows:
        md += ["## 六维得分", "", "| 维度 | 得分 | 满分 | 得分率 |", "|---|---|---|---|"]
        for r in rows:
            md.append(f"| {r['dim']} | {r['score']} | {r['cap']} | {r['ratio']}% |")
        md.append("")
    md += ["## 定向优化提示词", ""]
    for pr in prompts:
        md.append(f"### {pr['dimension']}")
        md.append(f"- 检测信号：{pr['signal']}")
        md.append(f"- 优化动作：{pr['action']}")
        md.append("")
    md += ["## 五轮升级 Playbook", ""]
    for i, pl in enumerate(UPGRADE_PLAYBOOK, 1):
        md.append(f"{i}. {pl}")
    md += ["", "## 触发条件", ""]
    for t in guidance["触发条件"]:
        md.append(f"- {t}")
    text = "\n".join(md)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
        print("已写入：" + a.out)
    elif not a.json:
        print(text)


if __name__ == "__main__":
    main()
