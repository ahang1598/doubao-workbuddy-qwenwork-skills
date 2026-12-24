# -*- coding: utf-8 -*-
"""
new_patent_project.py —— 发明专利项目建档脚本

用法：
    python new_patent_project.py "发明名称" [输出根目录]
    python new_patent_project.py "一种轴流式谷物脱粒滚筒" D:/专利项目

功能：
    - 按统一规则创建项目目录（YYYYMMDD_发明名称/）
    - 生成标准子目录：01_交底书 02_检索 03_撰写 04_附图 05_交付 06_流程
    - 复制/生成空白检查表与模板索引
    - 输出项目信息卡 project_info.md

说明：
    本脚本只做目录与空白文件创建，不做任何技术内容生成。
"""

import os
import sys
import datetime
import re

SUBDIRS = [
    "01_交底书",
    "02_检索",
    "03_撰写",
    "04_附图",
    "05_交付",
    "06_流程",
]

FILE_PLAN = {
    "01_交底书": ["技术交底书.md"],
    "02_检索": ["检索报告.md", "三性预判表.md"],
    "03_撰写": ["权利要求书.md", "说明书.md", "说明书摘要.md", "术语与标记表.md"],
    "04_附图": ["附图标记清单.md", "附图自检表.md"],
    "05_交付": ["项目交付清单.md", "技术真实性确认函.md"],
    "06_流程": ["流程台账.md", "期限倒排表.md"],
}

TEMPLATE_NOTE = """> 本文件由 new_patent_project.py 自动生成（空白模板）。
> 填写时请对照技能包 patent-invention-pro 的 templates/ 目录下同名模板。
> 所有未提供的事实性内容，一律用 `【待补：具体说明】` 占位，**不得编造**。

"""


def safe_name(name: str) -> str:
    """将发明名称转换为安全的目录名"""
    cleaned = re.sub(r'[\\/:*?"<>|\r\n\t]', "", name).strip()
    return cleaned[:40] if cleaned else "未命名专利项目"


def create_project(title: str, root: str) -> str:
    today = datetime.datetime.now().strftime("%Y%m%d")
    project_dir = os.path.join(root, f"{today}_{safe_name(title)}")

    if os.path.exists(project_dir):
        print(f"[!] 目录已存在：{project_dir}")
    else:
        os.makedirs(project_dir, exist_ok=True)
        print(f"[+] 创建项目目录：{project_dir}")

    for sub in SUBDIRS:
        sub_path = os.path.join(project_dir, sub)
        os.makedirs(sub_path, exist_ok=True)
        for fname in FILE_PLAN.get(sub, []):
            fpath = os.path.join(sub_path, fname)
            if not os.path.exists(fpath):
                with open(fpath, "w", encoding="utf-8") as f:
                    f.write(TEMPLATE_NOTE)
                print(f"    └─ {sub}/{fname}")

    # 项目信息卡
    info_path = os.path.join(project_dir, "project_info.md")
    if not os.path.exists(info_path):
        with open(info_path, "w", encoding="utf-8") as f:
            f.write(
                f"""# 项目信息卡

| 项目 | 内容 |
|---|---|
| 发明名称（暂定） | {title} |
| 创建日期 | {datetime.datetime.now().strftime('%Y-%m-%d')} |
| 申请人 | 【待补】 |
| 发明人 | 【待补：真实发明人】 |
| 技术领域 | 【待补】 |
| 申请类型 | 发明 |
| 目标通道 | □ 常规　□ 优先审查　□ 保护中心快速预审 |
| 当前阶段 | 阶段一 · 技术交底与立项建档 |
| 负责人 | 【待补】 |

## 八阶段进度

| 阶段 | 内容 | 状态 |
|---|---|---|
| 1 | 技术交底与立项建档 | □进行中 □完成 |
| 2 | 专利检索与现有技术比对 | □未开始 □进行中 □完成 |
| 3 | 三性预判与授权风险评估 | □未开始 □进行中 □完成 |
| 4 | 权利要求书撰写 | □未开始 □进行中 □完成 |
| 5 | 说明书撰写 | □未开始 □进行中 □完成 |
| 6 | 专利附图制图 | □未开始 □进行中 □完成 |
| 7 | Word 排版封装与自检 | □未开始 □进行中 □完成 |
| 8 | 递交、流程监控与 OA 答复 | □未开始 □进行中 □完成 |

## 待补清单

| # | 待补项 | 责任方 | 状态 |
|---|---|---|---|
| 1 | 申请人/发明人信息 | | □待补 |
| 2 | 技术交底书 | | □待补 |
| 3 | 检索报告 | | □待补 |
"""
            )
        print(f"    └─ project_info.md")

    print(f"\n[✓] 项目已建档：{project_dir}")
    print("[!] 下一步：填写 01_交底书/技术交底书.md（未提供的信息一律标【待补】）")
    return project_dir


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    title = sys.argv[1]
    root = sys.argv[2] if len(sys.argv) > 2 else os.getcwd()
    root = os.path.abspath(root)
    os.makedirs(root, exist_ok=True)
    create_project(title, root)


if __name__ == "__main__":
    main()
