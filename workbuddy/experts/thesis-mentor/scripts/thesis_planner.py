#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""thesis_planner.py - 毕业论文规划脚本

输入专业与方向，输出论文规划：
  1. 选题建议（含可行性评估）
  2. 章节框架与每章字数分配
  3. 分阶段进度安排（周计划）
  4. 提醒条目

用法示例：
  python3 thesis_planner.py --major "工商管理" --direction "中小企业数字化转型"
  python3 thesis_planner.py --major "教育学" --direction "在线教学" --total-words 15000
"""

import argparse
import sys


def build_framework(major, direction, total_words):
    """根据专业/方向/总字数构建章节框架与字数分配。"""
    # 各章节占比（核心章节吃大头）
    weights = [
        ("第一章 绪论（研究背景、研究意义、文献综述、研究内容与方法）", 0.18),
        ("第二章 相关概念与理论基础", 0.15),
        ("第三章 现状分析与问题诊断", 0.20),
        ("第四章 对策建议 / 实证分析", 0.30),
        ("第五章 结论与展望", 0.10),
        ("参考文献与致谢", 0.07),
    ]
    # 依据总字数上下浮动
    def alloc(w):
        return max(500, int(w * total_words))

    lines = []
    for title, w in weights:
        lines.append(f"  - {title}：（约 {alloc(w)} 字）")
    return lines


def build_progress(weeks=12):
    """生成分周进度安排。"""
    stages = [
        (1, 2, "选题确认 + 撰写开题报告 + 与导师确认"),
        (3, 4, "文献检索与阅读，完成文献综述初稿"),
        (5, 6, "完善论文框架与调研/实验准备"),
        (7, 9, "正文主体写作（核心章节优先）"),
        (10, 11, "全文统稿、格式调整、自查引用"),
        (12, 12, "查重降重 + 答辩 PPT 与演练"),
    ]
    lines = []
    for start, end, task in stages:
        lines.append(f"  - 第 {start}-{end} 周：{task}")
    return lines


def plan(major, direction, total_words, weeks):
    major = major or "（未指定专业，请填写）"
    direction = direction or "（未指定方向，请填写）"
    out = []
    out.append("=" * 60)
    out.append("毕业论文规划方案")
    out.append(f"专业：{major}")
    out.append(f"研究方向：{direction}")
    out.append(f"目标字数：约 {total_words} 字，计划周期：{weeks} 周")
    out.append("=" * 60)

    # 1. 选题建议
    out.append("")
    out.append("一、选题建议（研究对象 + 研究角度 + 限定范围）")
    out.append(f"  建议题目示例：基于{direction}的{major}相关研究——请结合自身资料情况筛选细化")
    out.append("  可行性评估：")
    out.append("    ① 兴趣：是否愿意花一个学期深入？")
    out.append("    ② 资料：到知网/万方检索该方向，是否有近五年文献？")
    out.append("    ③ 范围：题目能否在限定篇幅内论证完毕？（过空/过窄均需调整）")
    out.append("  若三条均满足，可进入开题；否则请回退调整关键词或缩小范围。")

    # 2. 框架大纲与字数分配
    out.append("")
    out.append("二、章节框架与字数分配（约 %d 字）" % total_words)
    out.extend(build_framework(major, direction, total_words))

    # 3. 进度安排
    out.append("")
    out.append(f"三、分阶段进度安排（{weeks} 周）")
    out.extend(build_progress(weeks))

    # 4. 提醒
    out.append("")
    out.append("四、关键提醒")
    out.append("  - 写作前向导师确认框架，避免结构返工；")
    out.append("  - 引用一律规范标注，正文标注与参考文献一一对应；")
    out.append("  - 留足查重与答辩时间，勿把论文压到最后；")
    out.append("  - 坚持自己动笔，导师辅导而非代写，守住学术诚信。")
    out.append("")
    out.append("=" * 60)
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="毕业论文规划脚本：输入专业+方向，输出选题建议/框架大纲/字数分配/进度安排")
    parser.add_argument("--major", default="", help="专业，如 工商管理")
    parser.add_argument("--direction", default="", help="研究方向，如 中小企业数字化转型")
    parser.add_argument("--total-words", type=int, default=12000, help="目标总字数，默认 12000")
    parser.add_argument("--weeks", type=int, default=12, help="计划周数，默认 12")
    args = parser.parse_args(argv)

    if args.total_words <= 0:
        print("错误：目标字数必须为正数", file=sys.stderr)
        return 2

    print(plan(args.major, args.direction, args.total_words, args.weeks))
    return 0


if __name__ == "__main__":
    sys.exit(main())
