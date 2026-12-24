#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Remotion 微课工程合规自检
=================================
判定三件事：主体是否落在免费档、用途对应哪个许可档、分发形态是否触线；
同时扫描工程，给出署名与再分发风险的机器判定。

用法示例：
  python3 compliance_check.py --org-type for-profit --headcount 6 --usage creator
  python3 compliance_check.py --path ./my-course --org-type individual --usage creator --check-attribution
  python3 compliance_check.py --path ./dist --distribution bundled-runtime --org-type for-profit --headcount 10 --json

退出码：0 = PASS / 1 = ACTION_REQUIRED / 2 = NEED_WRITTEN_PERMISSION / 3 = BLOCKED
"""

import argparse
import json
import re
import sys
from pathlib import Path

URLS = {
    "license": "https://github.com/remotion-dev/remotion/blob/main/LICENSE.md",
    "faq": "https://www.remotion.dev/docs/license/faq",
    "terms": "https://www.remotion.dev/docs/terms",
    "buy": "https://www.remotion.pro/license",
}

ORG_TYPES = ["individual", "for-profit", "non-profit", "education", "government", "association"]
USAGE_TYPES = ["creator", "automator", "saas", "render-service", "native-app"]
DISTRIBUTION_TYPES = ["none", "knowledge-only", "bundled-runtime", "render-service", "rebranded"]

# 程序化渲染的特征（触发 Automators 判定）
AUTOMATION_PATTERNS = [
    r"renderMedia\s*\(", r"renderStill\s*\(", r"renderFrames\s*\(",
    r"renderMediaOnLambda", r"renderFramesOnLambda", r"renderStillOnLambda",
    r"renderMediaOnCloudrun", r"renderStillOnCloudrun",
    r"renderMediaOnVercel", r"renderStillOnVercel",
    r"renderMediaOnWeb", r"renderStillOnWeb",
    r"npx\s+remotion\s+render", r"npx\s+remotion\s+lambda", r"npx\s+remotion\s+cloudrun",
    r"@remotion/player", r"@remotion/lambda", r"@remotion/cloudrun",
    r"<\s*Player", r"RemotionPlayer",
]

# 官方 Agent Skills 文档的特征（再分发风险）
OFFICIAL_SKILL_PATTERNS = [
    r"Router for all Remotion skills",
    r"upstream_version\s*:",
    r"source_repository\s*:\s*https://github\.com/remotion-dev/skills",
    r"remotion-best-practices/remotion-create",
    r"sync-agent-skills",
]

CODE_SUFFIXES = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".py", ".sh", ".md", ".yml", ".yaml"}
SKIP_DIRS = {"node_modules", ".git", "out", "dist", "build", ".next", "cache"}


def iter_source_files(root: Path, limit: int = 3000):
    """遍历工程源文件，跳过依赖与产物目录。"""
    count = 0
    for p in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if not p.is_file() or p.suffix.lower() not in CODE_SUFFIXES:
            continue
        if p.stat().st_size > 2_000_000:
            continue
        yield p
        count += 1
        if count >= limit:
            return


def read_text(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def judge_tier(org_type: str, headcount: int):
    """返回 (等级, 说明)"""
    if org_type in ("education", "government", "association"):
        return "WRITTEN_PERMISSION_REQUIRED", (
            "教育机构 / 政府与公共部门 / 行业协会被单列，即使非营利也需先取得 Remotion 书面许可"
        )
    if org_type == "individual":
        return "FREE", "个人（含一人公司）适用免费档，可商用"
    if org_type == "non-profit":
        return "FREE", "合格的公益非营利适用免费档；可能被要求提供非营利证明"
    if org_type == "for-profit":
        if headcount <= 3:
            return "FREE", f"营利组织全员 {headcount} 人 ≤3，适用免费档，可商用"
        return "COMPANY", f"营利组织全员 {headcount} 人 ≥4，必须购买 Company License"
    return "UNKNOWN", f"未知主体类型：{org_type}"


def judge_option(usage: str, has_automation: bool):
    """返回付费主体应选档位"""
    automation = has_automation or usage in ("automator", "saas", "render-service", "native-app")
    if automation:
        return "Automators", "$0.01/次渲染，$100/月最低消费"
    return "Creators", "$25/席/月，按实际使用人计席"


def scan_project(root: Path):
    """扫描工程，返回发现项"""
    findings = {
        "has_remotion_dep": False,
        "automation_hits": [],
        "official_skill_copies": [],
        "nondeterministic": [],
        "has_license_file": False,
        "attribution": {"mentions_remotion": False, "links_license": False, "package_license": None},
        "file_count": 0,
    }

    pkg = root / "package.json"
    if pkg.exists():
        try:
            data = json.loads(read_text(pkg))
            deps = {}
            deps.update(data.get("dependencies") or {})
            deps.update(data.get("devDependencies") or {})
            findings["has_remotion_dep"] = any(k.startswith(("remotion", "@remotion/")) for k in deps)
            findings["attribution"]["package_license"] = data.get("license")
        except Exception:
            pass

    findings["has_license_file"] = any(
        (root / name).exists() for name in ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING")
    )

    automation_re = re.compile("|".join(AUTOMATION_PATTERNS), re.IGNORECASE)
    official_re = re.compile("|".join(OFFICIAL_SKILL_PATTERNS))
    random_re = re.compile(r"Math\.random\s*\(")
    frame_hook_re = re.compile(r"useFrame\s*\(")

    readme_text = ""
    for f in iter_source_files(root):
        findings["file_count"] += 1
        text = read_text(f)

        # 只在代码/脚本里判定自动化特征；md 中的命令示例不算（避免 README 误导判档）
        if f.suffix.lower() not in (".md", ".txt") and automation_re.search(text):
            findings["automation_hits"].append(str(f.relative_to(root)))
        if official_re.search(text):
            findings["official_skill_copies"].append(str(f.relative_to(root)))
        if f.suffix.lower() in (".ts", ".tsx", ".js", ".jsx"):
            if random_re.search(text):
                findings["nondeterministic"].append(f"{f.relative_to(root)}: Math.random")
            if frame_hook_re.search(text):
                findings["nondeterministic"].append(f"{f.relative_to(root)}: useFrame")

        if f.name.lower() in ("readme.md", "readme.txt", "readme"):
            readme_text += text

    blob = readme_text
    # 若没有 README，退回扫描所有 md
    if not blob:
        for f in iter_source_files(root):
            if f.suffix.lower() == ".md":
                blob += read_text(f)
        findings["attribution"]["mentions_remotion"] = bool(re.search(r"Remotion", blob, re.IGNORECASE))
        findings["attribution"]["links_license"] = bool(
            re.search(r"remotion\.dev/docs/license|remotion-dev/remotion/blob/main/LICENSE", blob)
        )

    return findings


def evaluate(args) -> dict:
    result = {
        "input": {
            "path": str(args.path) if args.path else None,
            "org_type": args.org_type,
            "headcount": args.headcount,
            "usage": args.usage,
            "distribution": args.distribution,
        },
        "level": "PASS",
        "license_tier": None,
        "tier_reason": None,
        "paid_option": None,
        "obligations": [],
        "blockers": [],
        "warnings": [],
        "scan": None,
    }

    scan = scan_project(args.path) if args.path else None
    result["scan"] = scan
    has_automation = bool(scan and scan["automation_hits"])

    # 1) 主体档位
    tier, reason = judge_tier(args.org_type, args.headcount)
    result["license_tier"] = tier
    result["tier_reason"] = reason

    # 2) 付费档位
    option, price = judge_option(args.usage, has_automation)
    if tier == "COMPANY":
        result["paid_option"] = f"{option}：{price}"
    elif tier == "FREE":
        result["paid_option"] = "无需购买（免费档）；自动化与 SaaS 同样免费"
    elif tier == "UNKNOWN":
        result["warnings"].append(f"主体类型无法判定：{args.org_type}，请人工确认")

    # 3) 分发形态
    dist = args.distribution
    if dist == "none":
        pass
    elif dist == "knowledge-only":
        result["obligations"].append(
            "文档须写明：Remotion 为专有许可，个人与 ≤3 人团队免费，教育机构需书面许可，更大组织请自行购证；并链接许可页"
        )
    elif dist in ("bundled-runtime", "native-app"):
        result["obligations"].append("必须提供抽象层：终端用户只能改参数，不能编辑或上传自己的 Remotion 代码")
        result["obligations"].append("分发方须持有 Company License，并履行渲染上报义务")
        result["obligations"].append("停止维护后仍须保持有效许可至少一年")
        if tier == "FREE":
            result["warnings"].append("免费档主体不应承担内置运行时分发，一旦由此产生持续渲染，仍会落入付费主体口径")
    elif dist == "render-service":
        result["obligations"].append("允许：用户仅调参、或由你的服务用 AI 生成代码并渲染")
        result["obligations"].append("禁止：用户上传/带入自己的 Remotion 工程代渲染（须 Remotion 书面批准）")
        result["obligations"].append("需按 Automators 档结算渲染量")
    elif dist == "rebranded":
        result["blockers"].append("改名包装当作自有产品：明确禁止，即使免费发布也不行")

    # 4) 主体等级与分发叠加
    if tier == "WRITTEN_PERMISSION_REQUIRED":
        if dist != "none":
            result["blockers"].append("未取得书面许可前，不得进行任何形式的分发")
        else:
            result["level"] = "NEED_WRITTEN_PERMISSION"
    if tier == "COMPANY":
        result["obligations"].append(f"采购 Company License（{option}）：{URLS['buy']}")
    # 免费档无需额外动作；署名在 --check-attribution 时单独校验

    # 5) 扫描结果
    if scan:
        if scan["official_skill_copies"]:
            result["blockers"].append(
                "检测到疑似 Remotion 官方 Agent Skills 文档副本（"
                + "、".join(scan["official_skill_copies"][:4])
                + "）：不可随包再分发，应删除并改为链接官方安装方式"
            )
        if scan["automation_hits"]:
            result["obligations"].append(
                "检测到程序化渲染特征（"
                + "、".join(scan["automation_hits"][:4])
                + "）：对公司许可主体属 Automators 档，按 $0.01/次、$100/月最低消费结算"
            )
        if scan["nondeterministic"]:
            result["warnings"].append(
                "非确定性或非帧驱动特征："
                + "、".join(scan["nondeterministic"][:4])
                + "（影响逐帧渲染一致性，非许可问题）"
            )
        attr = scan["attribution"]
        if args.check_attribution:
            if not attr["mentions_remotion"]:
                result["obligations"].append("README 未出现 Remotion 署名，应补充'本视频使用 Remotion 制作'")
            if not attr["links_license"]:
                result["obligations"].append("README 未链接 Remotion 许可页，应补充 " + URLS["license"])
            if not scan["has_license_file"]:
                result["warnings"].append("工程根目录无 LICENSE 文件，建议明确标注软件许可状态")
            if attr["package_license"] == "UNLICENSED":
                result["warnings"].append(
                    "package.json 的 license 为 UNLICENSED：若这是要分发的包，应改为你自己的许可（如 MIT），"
                    "同时声明 Remotion 依赖不在该许可内"
                )

    # 6) 汇总等级
    if result["blockers"]:
        result["level"] = "BLOCKED"
    elif result["level"] != "NEED_WRITTEN_PERMISSION":
        if result["obligations"] or result["warnings"]:
            result["level"] = "ACTION_REQUIRED"
        else:
            result["level"] = "PASS"

    return result


def render_text(r: dict) -> str:
    icon = {"PASS": "✅ PASS", "ACTION_REQUIRED": "⚠️  ACTION_REQUIRED",
            "NEED_WRITTEN_PERMISSION": "📝 NEED_WRITTEN_PERMISSION", "BLOCKED": "⛔ BLOCKED"}[r["level"]]
    lines = ["=" * 62, f"合规自检结论：{icon}", "=" * 62, ""]
    lines.append(f"主体：{r['input']['org_type']}，人数 {r['input']['headcount']}")
    lines.append(f"用途：{r['input']['usage']}；分发形态：{r['input']['distribution']}")
    lines.append("")
    lines.append(f"许可档判定：{r['license_tier']}")
    lines.append(f"  └ {r['tier_reason']}")
    if r["paid_option"]:
        lines.append(f"应付费档位：{r['paid_option']}")
    lines.append("")

    if r["blockers"]:
        lines.append("【阻断项】")
        for b in r["blockers"]:
            lines.append(f"  ⛔ {b}")
        lines.append("")
    if r["obligations"]:
        lines.append("【必做事项】")
        for i, o in enumerate(r["obligations"], 1):
            lines.append(f"  {i}. {o}")
        lines.append("")
    if r["warnings"]:
        lines.append("【提醒】")
        for w in r["warnings"]:
            lines.append(f"  · {w}")
        lines.append("")

    if r["scan"]:
        s = r["scan"]
        lines.append(f"工程扫描：{r['input']['path']}（{s['file_count']} 个文件）")
        lines.append(f"  Remotion 依赖：{'有' if s['has_remotion_dep'] else '无'}")
        lines.append(f"  程序化渲染特征：{len(s['automation_hits'])} 处")
        lines.append(f"  官方 skill 文档副本：{len(s['official_skill_copies'])} 处")
        lines.append(f"  LICENSE 文件：{'有' if s['has_license_file'] else '无'}")
        attr = s["attribution"]
        lines.append(f"  署名：提及 Remotion={'是' if attr['mentions_remotion'] else '否'}，"
                     f"链接许可页={'是' if attr['links_license'] else '否'}")
        lines.append("")

    lines.append("条款出处：")
    lines.append(f"  · {URLS['license']}")
    lines.append(f"  · {URLS['faq']}")
    lines.append(f"  · {URLS['terms']}")
    lines.append("")
    lines.append("提示：本自检为合规导航，不构成法律意见；以 Remotion 书面答复为准。")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="Remotion 微课工程合规自检")
    ap.add_argument("--path", type=Path, help="微课工程路径，用于扫描登记")
    ap.add_argument("--org-type", default="individual", choices=ORG_TYPES)
    ap.add_argument("--headcount", type=int, default=1, help="主体全员人数，含不使用 Remotion 的人")
    ap.add_argument("--usage", default="creator", choices=USAGE_TYPES)
    ap.add_argument("--distribution", default="none", choices=DISTRIBUTION_TYPES)
    ap.add_argument("--check-attribution", action="store_true", help="检查署名与许可链接")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args()

    if args.path and not args.path.exists():
        print(f"路径不存在：{args.path}", file=sys.stderr)
        sys.exit(64)

    r = evaluate(args)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print(render_text(r))

    sys.exit({"PASS": 0, "ACTION_REQUIRED": 1, "NEED_WRITTEN_PERMISSION": 2, "BLOCKED": 3}[r["level"]])


if __name__ == "__main__":
    main()
